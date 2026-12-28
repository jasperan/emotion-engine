"""Settings contract: opt-in features stay opt-in, and env.example stays truthful.

The default simulation path must stay byte-identical (seeded, deterministic), so every
newer behaviour ships behind a flag that is off unless the operator turns it on.
"""
from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from emotionsim.core.config import Settings

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "emotionsim"

# Flags that gate behaviour changing the default run. Call sites must use ``is True`` so
# MagicMock settings in unit tests (truthy, but not True) never switch a feature on.
IDENTITY_GATED_FLAGS = (
    "llm_cache_enabled",
    "emotion_dimensions_enabled",
    "rumor_distortion_enabled",
    "dynamic_spawning_enabled",
    "theory_of_mind_enabled",
    "grounded_agents_enabled",
)
OPT_IN_FLAGS = IDENTITY_GATED_FLAGS + ("graph_memory_enabled",)


@pytest.fixture
def clean_env(monkeypatch):
    """Settings built from code defaults only: no .env file, no exported overrides."""
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
    return lambda **overrides: Settings(_env_file=None, **overrides)


@pytest.mark.parametrize("flag", OPT_IN_FLAGS)
def test_opt_in_features_default_to_off(clean_env, flag):
    assert getattr(clean_env(), flag) is False


def _parents(tree: ast.AST) -> dict[ast.AST, ast.AST]:
    return {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}


def test_opt_in_flags_are_read_with_an_identity_check():
    offenders, checked = [], 0
    for path in sorted(PKG.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        parents = _parents(tree)
        for node in ast.walk(tree):
            if not (isinstance(node, ast.Attribute) and node.attr in IDENTITY_GATED_FLAGS):
                continue
            if isinstance(node.ctx, ast.Store):
                continue  # switching the feature on, not reading it
            if isinstance(node.value, ast.Name) and node.value.id == "self":
                continue  # agent/engine instance attribute, not the Settings field
            checked += 1
            parent = parents[node]
            gated = (
                isinstance(parent, ast.Compare)
                and parent.left is node
                and len(parent.ops) == 1
                and isinstance(parent.ops[0], ast.Is)
                and isinstance(parent.comparators[0], ast.Constant)
                and parent.comparators[0].value is True
            )
            if not gated:
                offenders.append(f"{path.relative_to(ROOT)}:{node.lineno} reads .{node.attr} without `is True`")
    assert checked >= 5, f"scan found only {checked} reads of the opt-in flags"
    assert not offenders, "\n".join(offenders)


def _env_example() -> dict[str, str]:
    values = {}
    for line in (ROOT / "env.example").read_text(encoding="utf-8").splitlines():
        match = re.match(r"^([A-Z][A-Z0-9_]*)=(.*)$", line)
        if match:
            values[match.group(1)] = match.group(2).split("#")[0].strip()
    return values


def test_env_example_keys_are_consumed_by_something():
    consumers = (ROOT / "docker-compose.yml").read_text() + (ROOT / "install.sh").read_text()
    orphans = [
        key
        for key in _env_example()
        if key.lower() not in Settings.model_fields and key not in consumers
    ]
    assert not orphans, f"env.example keys that no setting, compose file or installer reads: {orphans}"


def test_env_example_values_match_the_code_defaults(clean_env):
    drift = []
    for key, text in _env_example().items():
        field = Settings.model_fields.get(key.lower())
        if field is None:
            continue
        if clean_env(**{key.lower(): text}).model_dump()[key.lower()] != field.default:
            drift.append(f"{key}={text} (code default: {field.default!r})")
    assert not drift, "env.example disagrees with core/config.py:\n" + "\n".join(drift)
