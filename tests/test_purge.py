import json
import os
from pathlib import Path

from scripts.purge_v1_artifacts import iter_inventory, main


def _vault(tmp_path: Path) -> Path:
    vault = tmp_path / "vault"
    (vault / "data").mkdir(parents=True)
    (vault / "views" / "topics").mkdir(parents=True)
    (vault / "development").mkdir()
    (vault / "narrative").mkdir()
    (vault / "prompts").mkdir()
    (vault / "tests").mkdir()
    (vault / "data" / "narrative.sqlite").write_bytes(b"sqlite")
    (vault / "views" / "topics" / "1.md").write_text("# topic\n", encoding="utf-8")
    (vault / "views" / "topics.csv").write_text("id\n", encoding="utf-8")
    (vault / "views.rar").write_bytes(b"rar")
    (vault / "development" / "audit.md").write_text("audit\n", encoding="utf-8")
    (vault / "development" / "backfill_progress.txt").write_text("1\n", encoding="utf-8")
    (vault / "development" / "full_process_guide.md").write_text("guide\n", encoding="utf-8")
    (vault / "narrative" / "cli.py").write_text("print('ok')\n", encoding="utf-8")
    (vault / "prompts" / "extract_v1.md").write_text("prompt\n", encoding="utf-8")
    (vault / "Agent.md").write_text("agent\n", encoding="utf-8")
    (vault / "PKB_Narrative_root.md").write_text("root\n", encoding="utf-8")
    pycache = vault / "narrative" / "__pycache__"
    pycache.mkdir()
    (pycache / "cli.cpython-312.pyc").write_bytes(b"pyc")
    return vault


def test_dry_run_is_noop(tmp_path):
    vault = _vault(tmp_path)
    report = tmp_path / "dry.json"
    code = main(["--vault", str(vault), "--report", str(report)])
    assert code == 0
    assert (vault / "data" / "narrative.sqlite").is_file()
    assert (vault / "views" / "topics" / "1.md").is_file()
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert payload["mode"] == "dry_run"
    assert payload["counts"]["DELETE"] >= 1


def test_execute_requires_confirm(tmp_path):
    vault = _vault(tmp_path)
    code = main(["--vault", str(vault), "--execute"])
    assert code == 2
    assert (vault / "data" / "narrative.sqlite").is_file()


def test_execute_removes_generated_and_keeps_source(tmp_path):
    vault = _vault(tmp_path)
    archive = tmp_path / "archive"
    report = tmp_path / "exec.json"
    code = main(
        [
            "--vault",
            str(vault),
            "--execute",
            "--confirm",
            "--archive-dir",
            str(archive),
            "--report",
            str(report),
        ]
    )
    assert code == 0
    assert not (vault / "data" / "narrative.sqlite").exists()
    assert not (vault / "views" / "topics" / "1.md").exists()
    assert not (vault / "views.rar").exists()
    assert not (vault / "development" / "audit.md").exists()
    assert (vault / "narrative" / "cli.py").is_file()
    assert (vault / "Agent.md").is_file()
    assert (vault / "development" / "full_process_guide.md").is_file()
    assert (archive / "data" / "narrative.sqlite").is_file()


def test_pkb_source_outside_vault_cannot_be_deleted(tmp_path):
    vault = _vault(tmp_path)
    outsider = tmp_path / "pkb_note.md"
    outsider.write_text("private\n", encoding="utf-8")
    rows = iter_inventory(vault)
    assert all(not row["path"].startswith("..") for row in rows)
    assert outsider.is_file()


def test_path_escape_and_symlink_bypass_fail(tmp_path):
    vault = _vault(tmp_path)
    target = tmp_path / "outside.txt"
    target.write_text("secret\n", encoding="utf-8")
    link = vault / "views" / "escape.md"
    try:
        os.symlink(target, link)
    except OSError:
        return
    rows = {row["path"]: row for row in iter_inventory(vault)}
    assert rows["views/escape.md"]["action"] == "REVIEW"
    archive = tmp_path / "archive"
    main(["--vault", str(vault), "--execute", "--confirm", "--archive-dir", str(archive)])
    assert target.is_file()
    assert link.exists() or not target.read_text(encoding="utf-8") == ""


def test_rerun_is_safe_and_missing_dirs_do_not_fallback(tmp_path):
    vault = _vault(tmp_path)
    archive = tmp_path / "archive"
    first = main(["--vault", str(vault), "--execute", "--confirm", "--archive-dir", str(archive)])
    second = main(["--vault", str(vault), "--execute", "--confirm", "--archive-dir", str(tmp_path / "archive2")])
    assert first == 0
    assert second == 0
    assert (vault / "narrative" / "cli.py").is_file()
    empty = tmp_path / "empty_vault"
    empty.mkdir()
    (empty / "Agent.md").write_text("agent\n", encoding="utf-8")
    code = main(["--vault", str(empty), "--execute", "--confirm", "--archive-dir", str(tmp_path / "archive3")])
    assert code == 0
    assert (empty / "Agent.md").is_file()
