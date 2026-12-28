"""`emotionsim dev` finds the dashboard from any folder."""
from emotionsim.core import runtime


def _package_in(folder, monkeypatch):
    monkeypatch.setattr(runtime, "__file__", str(folder / "emotionsim" / "core" / "runtime.py"))


def _dashboard_in(folder):
    (folder / "frontend").mkdir(parents=True)
    (folder / "frontend" / "package.json").write_text("{}")
    return folder / "frontend"


def test_the_dashboard_of_the_clone_is_used_from_elsewhere(tmp_path, monkeypatch):
    _package_in(tmp_path / "clone", monkeypatch)
    dashboard = _dashboard_in(tmp_path / "clone")
    _dashboard_in(tmp_path / "other project")
    monkeypatch.chdir(tmp_path / "other project")
    assert runtime.frontend_dir() == dashboard


def test_an_installed_package_uses_the_clone_it_is_started_in(tmp_path, monkeypatch):
    _package_in(tmp_path / "site-packages", monkeypatch)
    monkeypatch.chdir(tmp_path)
    assert runtime.frontend_dir() is None
    assert _dashboard_in(tmp_path) == runtime.frontend_dir()
