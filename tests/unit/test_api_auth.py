"""API authentication and source-root boundary tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from research_os.config import settings
from research_os.main import app


def test_health_stays_open_when_api_key_is_set(monkeypatch):
    monkeypatch.setattr(settings, "api_key", "secret")
    resp = TestClient(app).get("/health")
    assert resp.status_code == 200


def test_research_routes_require_the_configured_api_key(monkeypatch):
    monkeypatch.setattr(settings, "api_key", "secret")
    client = TestClient(app)

    assert client.get("/research/run_missing").status_code == 401
    assert client.get("/research/run_missing", headers={"X-API-Key": "wrong"}).status_code == 401
    # With the right key the request reaches the handler and returns 404.
    assert client.get(
        "/research/run_missing", headers={"X-API-Key": "secret"}
    ).status_code == 404

    assert client.post(
        "/research", json={"question": "Does the API require a key?"}
    ).status_code == 401


def test_source_root_rejects_traversal_before_creating_a_run(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "api_key", None)
    monkeypatch.setattr(settings, "source_root", str(tmp_path))
    client = TestClient(app)

    resp = client.post(
        "/research",
        json={"question": "Read a file outside the root", "sources": [{"path": "../outside.md"}]},
    )
    assert resp.status_code == 403
    assert "outside" in resp.json()["detail"]


def test_source_root_disabled_keeps_the_trusted_local_path(monkeypatch):
    monkeypatch.setattr(settings, "api_key", None)
    monkeypatch.setattr(settings, "source_root", None)
    from research_os.main import _safe_source_path

    assert _safe_source_path("tests/fixtures/sample_paper.md") == "tests/fixtures/sample_paper.md"
