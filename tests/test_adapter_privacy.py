import json
from pathlib import Path

from narrative.pipeline import run_project
from shared.cursor_llm import CursorAdapter


def test_live_run_blocked_until_adapter_proven(fixture_project):
    config, vault = fixture_project
    proof = vault / "development" / "v2"
    proof.mkdir(parents=True)
    (proof / "02_cursor_adapter_proof.json").write_text(json.dumps({"proven": False}), encoding="utf-8")
    result = run_project(config.project_id, mode="initial_backfill", vault=vault, config=config, live=True)
    assert result["status"] == "blocked_policy"
    assert result["reason"] == "adapter_not_proven"
    assert not (vault / "runtime" / "projects" / config.project_id / "evidence.jsonl").exists()


def test_adapter_flags_closed():
    adapter = CursorAdapter()
    assert adapter.shell_enabled is False
    assert adapter.force is False
    assert adapter.yolo is False


def test_adapter_ask_does_not_put_prompt_on_argv():
    source = Path(__file__).resolve().parents[1].joinpath("shared", "cursor_llm.py").read_text(encoding="utf-8")
    assert "communicate(input=prompt" in source or "input=prompt" in source
    assert '"auto",\n            prompt,' not in source
    assert 'API_KEY_ENV = "CURSOR_API_KEY"' in source


def test_gitignore_covers_runtime():
    text = Path(__file__).resolve().parents[1].joinpath(".gitignore").read_text(encoding="utf-8")
    for needle in ("runtime/", "data/", "views/", "config/projects.local.json"):
        assert needle in text
