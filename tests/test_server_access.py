"""Which web pages may listen to runs, and which host names the server answers to."""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from emotionsim.core.config import get_settings
from emotionsim.main import app, check_hosts
from emotionsim.models.run import Run
from emotionsim.models.scenario import Scenario


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(get_settings(), "sqlite_db_path", str(tmp_path / "api.db"))
    monkeypatch.setattr(get_settings(), "database_backend", "auto")
    monkeypatch.setattr("emotionsim.core.runtime.probe_oracle", lambda *_, **__: False)
    monkeypatch.setattr(get_settings(), "cors_origins", "https://sim.example.org")
    with TestClient(app) as client:
        yield client


@pytest.fixture
def run_id(client) -> str:
    scenario = client.get("/api/scenarios/").json()[0]["id"]
    return client.post("/api/runs/", json={"scenario_id": scenario}).json()["id"]


@pytest.mark.parametrize("origin, host", [
    (None, "localhost:8000"),
    ("https://sim.example.org", "api.example.org"),
    ("http://192.168.1.20:3000", "192.168.1.20:8000"),
    ("http://localhost:5174", "127.0.0.1:8000"),  # the development server passes requests on
    ("http://[::1]:3000", "[::1]:8000"),
])
def test_the_dashboard_and_programs_can_follow_a_run(client, run_id, origin, host):
    headers = {"host": host, **({"origin": origin} if origin else {})}
    with client.websocket_connect(f"/api/ws/{run_id}", headers=headers) as ws:
        assert ws.receive_json()["event"] == "connected"


@pytest.mark.parametrize("origin", [
    "http://evil.example", "https://sim.example.org.evil.example", "http://sim.example.org", "null", "http://[broken",
])
def test_pages_of_other_sites_cannot(client, run_id, origin):
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(f"/api/ws/{run_id}", headers={"host": "localhost:8000", "origin": origin}):
            pass


@pytest.mark.parametrize("allowed, host, status", [
    ("", "evil.example", 200),
    ("sim.example.org, 192.168.1.20", "sim.example.org:8000", 200),
    ("sim.example.org, 192.168.1.20", "192.168.1.20", 200),
    ("sim.example.org", "localhost:8000", 200),
    ("sim.example.org", "evil.example", 400),
])
def test_allowed_hosts(allowed, host, status):
    small = FastAPI()
    small.get("/")(lambda: "ok")
    check_hosts(small, allowed)
    assert TestClient(small).get("/", headers={"host": host}).status_code == status
