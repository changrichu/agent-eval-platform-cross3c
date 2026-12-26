import pytest

from agent_eval_platform.adapters.ark_agent import ArkAgentAdapter, ArkNotConfiguredError
from agent_eval_platform.storage import SqliteStorage


def test_ark_without_key_errors_with_offline_hint(monkeypatch):
    monkeypatch.delenv("ARK_API_KEY", raising=False)
    monkeypatch.delenv("ARK_MODEL", raising=False)
    with pytest.raises(ArkNotConfiguredError, match="--offline"):
        ArkAgentAdapter()


def test_sqlite_storage_baseline_roundtrip(tmp_path):
    storage = SqliteStorage(tmp_path / "eval.db")
    report = {
        "generated_at": "2026-12-26T00:00:00+00:00", "mode": "offline",
        "target": "mock", "caseset_version": "v0.1.0",
        "dimensions": {"task_success": 1.0}, "detail": {}, "cases": [],
    }
    storage.save(report, is_baseline=True)
    baseline = storage.latest_baseline("v0.1.0", "mock")
    assert baseline["dimensions"]["task_success"] == 1.0
    storage.close()
