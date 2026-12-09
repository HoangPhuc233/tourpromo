import importlib

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import Settings


def test_database_url_gets_psycopg_driver():
    assert (
        Settings(database_url="postgres://u:p@h/db").database_url == "postgresql+psycopg://u:p@h/db"
    )


def test_production_refuses_dev_keys():
    with pytest.raises(ValidationError, match="INTERNAL_API_KEY"):
        Settings(environment="production", admin_api_key="a" * 20)
    with pytest.raises(ValidationError, match="ADMIN_API_KEY"):
        Settings(environment="production", internal_api_key="i" * 20)
    Settings(environment="production", internal_api_key="i" * 20, admin_api_key="a" * 20)


def test_serve_mounts_api_and_spa(tmp_path, monkeypatch, client):
    (tmp_path / "index.html").write_text("<div id=root></div>")
    monkeypatch.setenv("STATIC_DIR", str(tmp_path))
    import app.serve as serve

    web = TestClient(importlib.reload(serve).app)
    assert web.get("/api/health").json()["status"] == "ok"
    assert "root" in web.get("/campaigns/1").text
    assert "X-Request-ID" in web.get("/api/health").headers


def test_internal_key_accepts_shared_name(monkeypatch):
    monkeypatch.setenv("PROMO_INTERNAL_KEY", "shared-key-123456")
    assert Settings().internal_api_key == "shared-key-123456"
