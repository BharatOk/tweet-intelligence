import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from backend.tweet_intelligence import core
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner


def _make_client(tmp_path: Path):
    owner = DatabaseOwner(":memory:")
    owner.init_schema()
    config = ConfigManager(tmp_path / "settings.json")
    config.load_settings()
    app = core.create_app(db_owner=owner, config_manager=config)
    return owner, config, TestClient(app)


def test_settings_get_redacts_llm_api_key(tmp_path):
    owner, config, client = _make_client(tmp_path)
    try:
        config.update_settings({"llm": {"api_key": "sk-secret-1234", "enabled": True}})

        resp = client.get("/v1/settings")
        assert resp.status_code == 200
        body = resp.json()
        assert body["ok"] is True
        llm = body["data"]["llm"]
        assert llm["api_key"] == "***REDACTED***"
        assert llm["api_key_set"] is True
        assert "sk-secret-1234" not in resp.text
    finally:
        owner.close()


def test_settings_put_redacted_placeholder_preserves_stored_key(tmp_path):
    owner, config, client = _make_client(tmp_path)
    try:
        config.update_settings({"llm": {"api_key": "sk-secret-1234", "enabled": True}})

        resp = client.put("/v1/settings", json={"llm": {"api_key": "***REDACTED***", "model": "new-model"}})
        assert resp.status_code == 200
        body = resp.json()
        assert body["ok"] is True
        llm = body["data"]["llm"]
        assert llm["api_key"] == "***REDACTED***"
        assert llm["api_key_set"] is True
        assert llm["model"] == "new-model"

        stored = config.load_settings()
        assert stored["llm"]["api_key"] == "sk-secret-1234"
        assert stored["llm"]["model"] == "new-model"
    finally:
        owner.close()


def test_settings_put_accepts_new_api_key_and_can_clear(tmp_path):
    owner, config, client = _make_client(tmp_path)
    try:
        config.update_settings({"llm": {"api_key": "sk-old", "enabled": True}})

        resp = client.put("/v1/settings", json={"llm": {"api_key": "sk-new"}})
        assert resp.status_code == 200
        body = resp.json()["data"]["llm"]
        assert body["api_key"] == "***REDACTED***"
        assert body["api_key_set"] is True
        assert config.load_settings()["llm"]["api_key"] == "sk-new"

        resp2 = client.put("/v1/settings", json={"llm": {"api_key": ""}})
        assert resp2.status_code == 200
        body2 = resp2.json()["data"]["llm"]
        assert body2["api_key"] == ""
        assert body2["api_key_set"] is False
        assert config.load_settings()["llm"]["api_key"] == ""
    finally:
        owner.close()


def test_settings_get_no_key_reports_unset(tmp_path):
    owner, _config, client = _make_client(tmp_path)
    try:
        resp = client.get("/v1/settings")
        assert resp.status_code == 200
        llm = resp.json()["data"]["llm"]
        assert llm["api_key"] == ""
        assert llm["api_key_set"] is False
    finally:
        owner.close()
