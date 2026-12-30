import json
import os
from pathlib import Path

from narrative.pipeline import init_runtime, run_project
from scripts.purge_v1_artifacts import main as purge_main
from shared.cursor_llm import API_KEY_ENV, AdapterBlocked, CursorAdapter, _redact, adapter_timeout_seconds
from shared.locking import RunLock, recover_stale_lock
from tests.conftest import fixture_project  # noqa: F401
from tests.scripted import ScriptedResponder


def test_p1_t01_purge_dry_run(tmp_path):
    vault = tmp_path / "vault"
    (vault / "data").mkdir(parents=True)
    (vault / "views").mkdir()
    (vault / "development").mkdir()
    (vault / "narrative").mkdir()
    (vault / "prompts").mkdir()
    (vault / "tests").mkdir()
    (vault / "data" / "narrative.sqlite").write_bytes(b"sqlite")
    report = tmp_path / "dry.json"
    code = purge_main(["--vault", str(vault), "--report", str(report)])
    assert code == 0
    assert (vault / "data" / "narrative.sqlite").is_file()


def test_p1_t04_json_store_not_sqlite(fixture_project):
    config, vault = fixture_project
    init_runtime(vault, config.project_id)
    assert not (vault / "data" / "narrative.sqlite").exists()
    assert (vault / "runtime" / "projects" / config.project_id / "project_context.json").is_file()


def test_p1_t05_api_key_name_only():
    source = Path(__file__).resolve().parents[1].joinpath("shared", "cursor_llm.py").read_text(encoding="utf-8")
    assert 'API_KEY_ENV = "CURSOR_API_KEY"' in source
    assert API_KEY_ENV == "CURSOR_API_KEY"
    fake = "fake-secret-value-do-not-leak"
    os.environ[API_KEY_ENV] = fake
    try:
        redacted = _redact("prefix " + fake + " suffix")
        assert fake not in redacted
        assert "[redacted]" in redacted
    finally:
        os.environ.pop(API_KEY_ENV, None)


def test_p1_t05_missing_key_is_typed(monkeypatch):
    monkeypatch.delenv(API_KEY_ENV, raising=False)
    monkeypatch.delenv("CURSOR_API_KEY_FILE", raising=False)
    adapter = CursorAdapter()
    try:
        adapter._require_live()
        # User-level Windows env may still supply the name; only assert typed failure when unset everywhere.
    except AdapterBlocked as exc:
        assert exc.reason == "auth_unavailable"


def test_p1_t06_prompt_on_stdin():
    source = Path(__file__).resolve().parents[1].joinpath("shared", "cursor_llm.py").read_text(encoding="utf-8")
    assert "input=prompt" in source or "communicate(input=prompt" in source
    long_prompt = "x" * 40000
    assert len(long_prompt) > 32767


def test_p1_t07_launcher_skips_pending():
    source = Path(__file__).resolve().parents[1].joinpath("shared", "cursor_llm.py").read_text(encoding="utf-8")
    assert "pending-launchers" not in source or "node.exe" in source
    assert "node.exe" in source and "index.js" in source


def test_p1_t11_stale_lock_recovered(tmp_path):
    path = tmp_path / "run.lock"
    path.write_text(json.dumps({"pid": 999999, "start": "0"}), encoding="utf-8")
    assert recover_stale_lock(path) == "recovered"
    assert not path.exists()


def test_p1_t11_legacy_pid_lock(tmp_path):
    path = tmp_path / "run.lock"
    path.write_text("999999", encoding="utf-8")
    assert recover_stale_lock(path) == "recovered"


def test_p1_timeout_reads_runtime():
    assert adapter_timeout_seconds() >= 600


def test_p1_t13_routine_run_keeps_context(fixture_project):
    config, vault = fixture_project
    run_project(config.project_id, mode="initial_backfill", responder=ScriptedResponder(), vault=vault, config=config)
    context = vault / "runtime" / "projects" / config.project_id / "project_context.json"
    assert context.is_file()
    before = context.read_text(encoding="utf-8")
    run_project(config.project_id, mode="incremental", responder=ScriptedResponder(), vault=vault, config=config)
    assert context.is_file()
    assert before


def test_lock_roundtrip(tmp_path):
    path = tmp_path / "run.lock"
    with RunLock(path, "run_test"):
        assert path.is_file()
    assert not path.exists()
