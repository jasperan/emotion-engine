"""Architecture checks: layering, persistence split, event-loop hygiene, tenant scoping.

Pure ``ast`` scans of ``emotionsim/``: nothing is imported or executed, so the checks are
fast and independent of Oracle, Ollama or vLLM.
"""
from __future__ import annotations

import ast
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "emotionsim"

# A module may import its own layer and lower ones, never a higher one. Packages that
# import each other lazily (llm/storage, agents/simulation) share a layer.
LAYERS = {
    "core": 0, "schemas": 0, "acp": 0, "datalake": 0, "tui": 0,
    "models": 1,
    "auth": 2,
    "llm": 3, "storage": 3,
    "services": 4, "scenarios": 4,
    "agents": 5, "simulation": 5,
    "eval": 6, "api": 6, "lab": 6,
}
ROOT_LAYER = 7  # emotionsim/cli.py, main.py: entry points on top


def _parse_all() -> list[tuple[Path, ast.Module]]:
    return [
        (path, ast.parse(path.read_text(encoding="utf-8"), filename=str(path)))
        for path in sorted(PKG.rglob("*.py"))
    ]


def _rel(path: Path) -> str:
    return path.relative_to(PKG.parent).as_posix()


def _package_of(path: Path) -> str | None:
    """Top-level subpackage of ``emotionsim`` the file lives in (None for root modules)."""
    parts = path.relative_to(PKG).parts
    return parts[0] if len(parts) > 1 else None


def _imported_modules(path: Path, tree: ast.Module) -> list[tuple[int, str]]:
    """(lineno, absolute dotted module) for every import in the file, nested ones included."""
    package_parts = list(path.relative_to(PKG.parent).with_suffix("").parts)[:-1]
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.extend((node.lineno, alias.name) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package_parts[: len(package_parts) - (node.level - 1)]
                module = ".".join(base + ([node.module] if node.module else []))
            else:
                module = node.module or ""
            if module == "emotionsim":  # ``from emotionsim import cli``
                found.extend((node.lineno, f"emotionsim.{alias.name}") for alias in node.names)
            else:
                found.append((node.lineno, module))
    return found


def test_every_package_has_a_layer():
    packages = {p.parent.name for p in PKG.glob("*/*.py")}
    unknown = sorted(packages - LAYERS.keys())
    assert not unknown, f"add new emotionsim subpackages to LAYERS in this file: {unknown}"


def test_layers_only_import_downward():
    violations = []
    for path, tree in _parse_all():
        source_pkg = _package_of(path)
        source_layer = LAYERS.get(source_pkg, ROOT_LAYER) if source_pkg else ROOT_LAYER
        for lineno, module in _imported_modules(path, tree):
            parts = module.split(".")
            if parts[0] != "emotionsim" or len(parts) == 1 or parts[1] == "__version__":
                continue
            target_pkg = parts[1] if parts[1] in LAYERS else None
            if target_pkg is not None and target_pkg == source_pkg:
                continue
            target_layer = LAYERS[target_pkg] if target_pkg else ROOT_LAYER
            if target_layer > source_layer:
                violations.append(f"{_rel(path)}:{lineno} imports {module}")
    assert not violations, (
        "lower layers must not import higher ones (api/cli/main > simulation/agents > "
        "services/scenarios > llm/storage > auth > models > core):\n" + "\n".join(violations)
    )


def _imports_of(prefixes: tuple[str, ...], package: str) -> list[str]:
    hits = []
    for path, tree in _parse_all():
        if _package_of(path) != package:
            continue
        for lineno, module in _imported_modules(path, tree):
            if any(module == p or module.startswith(p + ".") for p in prefixes):
                hits.append(f"{_rel(path)}:{lineno} imports {module}")
    return hits


def test_orm_models_and_pydantic_schemas_stay_separate():
    hits = _imports_of(("pydantic", "pydantic_settings", "emotionsim.schemas"), "models")
    hits += _imports_of(("sqlalchemy", "emotionsim.models"), "schemas")
    assert not hits, "models/ is SQLAlchemy only, schemas/ is Pydantic only:\n" + "\n".join(hits)


def test_orm_classes_live_in_models_packages():
    orm_bases = {"Base", "DatalakeBase", "DeclarativeBase"}
    allowed = {"emotionsim/core/database.py", "emotionsim/datalake/models.py"}
    stray = []
    for path, tree in _parse_all():
        if _package_of(path) == "models" or _rel(path) in allowed:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                bases = {b.id for b in node.bases if isinstance(b, ast.Name)}
                if bases & orm_bases:
                    stray.append(f"{_rel(path)}:{node.lineno} class {node.name}")
    assert not stray, "ORM tables belong in emotionsim/models/:\n" + "\n".join(stray)


def test_sync_sqlalchemy_is_confined_to_the_datalake_store():
    """Everything else talks to the database through the async engine and AsyncSession."""
    sync_names = {"create_engine", "sessionmaker"}
    stray = []
    for path, tree in _parse_all():
        if _rel(path) == "emotionsim/datalake/store.py":
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("sqlalchemy"):
                stray.extend(
                    f"{_rel(path)}:{node.lineno} imports {a.name}"
                    for a in node.names
                    if a.name in sync_names
                )
            elif isinstance(node, ast.Call) and _dotted(node.func).split(".")[-1] in sync_names:
                stray.append(f"{_rel(path)}:{node.lineno} calls {_dotted(node.func)}()")
    assert not stray, "use create_async_engine/async_sessionmaker:\n" + "\n".join(stray)


def _dotted(node: ast.AST) -> str:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
    return ".".join(reversed(parts))


BLOCKING_CALLS = {
    "time.sleep", "os.system",
    "subprocess.run", "subprocess.call", "subprocess.check_call", "subprocess.check_output",
    "requests.get", "requests.post", "requests.put", "requests.delete", "requests.request",
    "httpx.get", "httpx.post", "httpx.put", "httpx.delete", "httpx.request", "httpx.Client",
    "urllib.request.urlopen",
}


class _BlockingCallFinder(ast.NodeVisitor):
    def __init__(self, relpath: str):
        self.relpath = relpath
        self.in_async: list[bool] = []
        self.hits: list[str] = []

    def visit_AsyncFunctionDef(self, node):
        self.in_async.append(True)
        self.generic_visit(node)
        self.in_async.pop()

    def visit_FunctionDef(self, node):
        self.in_async.append(False)
        self.generic_visit(node)
        self.in_async.pop()

    def visit_Call(self, node):
        if self.in_async and self.in_async[-1] and _dotted(node.func) in BLOCKING_CALLS:
            self.hits.append(f"{self.relpath}:{node.lineno} {_dotted(node.func)}()")
        self.generic_visit(node)


def test_async_functions_do_not_block_the_event_loop():
    """Handlers and engine code run on one loop; blocking calls go through asyncio.to_thread."""
    hits = []
    for path, tree in _parse_all():
        finder = _BlockingCallFinder(_rel(path))
        finder.visit(tree)
        hits.extend(finder.hits)
    assert not hits, "blocking call inside async def (use an async client or asyncio.to_thread):\n" + "\n".join(hits)


def _handlers_with_calls(tree: ast.Module):
    """Yield (function node, route path, called helper names) for every routed handler."""
    prefix = ""
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and isinstance(node.value, ast.Call)
            and _dotted(node.value.func) == "APIRouter"
        ):
            for kw in node.value.keywords:
                if kw.arg == "prefix" and isinstance(kw.value, ast.Constant):
                    prefix = kw.value.value
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for deco in node.decorator_list:
            if (
                isinstance(deco, ast.Call)
                and isinstance(deco.func, ast.Attribute)
                and _dotted(deco.func.value) == "router"
                and deco.func.attr in {"get", "post", "put", "patch", "delete", "websocket"}
                and deco.args
                and isinstance(deco.args[0], ast.Constant)
            ):
                calls = {_dotted(n.func) for n in ast.walk(node) if isinstance(n, ast.Call)}
                yield node, prefix + deco.args[0].value, calls


TENANT_GUARDS = {"ensure_visible", "_authorize_run"}
OWNED_ID_PARAMS = ("{run_id}", "{scenario_id}")


def test_routes_addressing_a_run_or_scenario_enforce_tenant_visibility():
    """A private row must answer 404 to every caller but its owner (see auth/deps.ensure_visible)."""
    api = PKG / "api"
    unguarded, checked = [], 0
    for path in sorted(api.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for fn, route, calls in _handlers_with_calls(tree):
            args = {a.arg for a in fn.args.args}
            addresses_owned_row = any(p in route for p in OWNED_ID_PARAMS) or "run_ids" in args
            if not addresses_owned_row:
                continue
            checked += 1
            if not calls & TENANT_GUARDS:
                unguarded.append(f"{_rel(path)}:{fn.lineno} {fn.name} ({route})")
    assert checked >= 10, f"route discovery found only {checked} owned-id handlers"
    assert not unguarded, "call ensure_visible/_authorize_run before touching the row:\n" + "\n".join(unguarded)


def test_datalake_store_is_only_called_through_a_worker_thread():
    """SimulationStore is synchronous SQLAlchemy: handlers must wrap it in _run_sync."""
    tree = ast.parse((PKG / "api" / "datalake.py").read_text(encoding="utf-8"))
    direct = [
        f"api/datalake.py:{n.lineno} store.{n.func.attr}()"
        for n in ast.walk(tree)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and isinstance(n.func.value, ast.Name)
        and n.func.value.id == "store"
        and n.func.attr != "close"
    ]
    assert not direct, "wrap in `await _run_sync(store.method, ...)`:\n" + "\n".join(direct)
