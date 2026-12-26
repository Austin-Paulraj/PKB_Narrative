"""Inventory and purge obsolete v1 generated artifacts.

Default mode is dry-run. Destructive deletion requires --execute --confirm.
Allowlisted roots only. Canonical-path and symlink/junction checks apply.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import sys
from datetime import datetime, timezone
from pathlib import Path

VAULT = Path(__file__).resolve().parents[1]

ALLOWLISTED_ROOTS = (
    "data",
    "views",
    "development",
    "narrative",
    "shared",
    "tests",
    "prompts",
    "config",
    "scripts",
    ".pytest_cache",
)

PRESERVE_NAMES = {
    "Agent.md",
    "PKB_Narrative_root.md",
    "Narrative_Inspect.ipynb",
    "pytest.ini",
    "requirements.txt",
    ".gitignore",
    ".obsidian",
}

DELETE_RELATIVE = {
    "data/narrative.sqlite",
    "data/narrative.sqlite-wal",
    "data/narrative.sqlite-shm",
    "data/narrative.sqlite-journal",
    "views.rar",
    "development/audit.md",
    "development/backfill_progress.txt",
}

DELETE_DIR_NAMES = {"__pycache__", ".pytest_cache"}
DELETE_PREFIXES = ("views/", "data/")
REVIEW_RELATIVE = {
    "development/adapter_proof.json",
    "development/daily_refresh.md",
    "config/sources.json",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def is_reparse_point(path: Path) -> bool:
    try:
        if path.is_symlink():
            return True
        if os.name == "nt":
            attrs = path.lstat().st_file_attributes  # type: ignore[attr-defined]
            return bool(attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    except OSError:
        return True
    return False


def canonical_under(path: Path, root: Path) -> Path | None:
    try:
        resolved = path.resolve()
        resolved.relative_to(root.resolve())
        return resolved
    except (OSError, ValueError):
        return None


def classify(rel: str, vault: Path) -> dict:
    rel_norm = rel.replace("\\", "/")
    name = Path(rel_norm).name
    top = rel_norm.split("/", 1)[0]
    record = {
        "path": rel_norm,
        "type": "dir" if (vault / rel_norm).is_dir() else "file",
        "producer": "v1_runtime" if rel_norm.startswith(("data/", "views/")) or name in DELETE_DIR_NAMES else "v1_or_repo",
        "purpose": "",
        "status": "present",
        "action": "PRESERVE",
        "reason": "source_or_unrelated",
        "recoverability": "n/a",
    }
    if name in PRESERVE_NAMES or top in {".git", ".obsidian"}:
        record.update(action="PRESERVE", reason="protected_source", purpose="repository_source")
        return record
    if rel_norm in REVIEW_RELATIVE:
        record.update(action="REVIEW", reason="not_auto_deleted", purpose="v1_or_config_note", recoverability="in_place")
        return record
    if rel_norm in DELETE_RELATIVE or any(rel_norm == p.rstrip("/") or rel_norm.startswith(p) for p in DELETE_PREFIXES):
        record.update(
            action="DELETE",
            reason="obsolete_v1_generated",
            purpose="v1_store_or_view",
            recoverability="archive_then_delete",
        )
        return record
    parts = rel_norm.split("/")
    if (
        name in DELETE_DIR_NAMES
        or any(part in DELETE_DIR_NAMES for part in parts)
        or rel_norm.endswith(".pyc")
    ):
        record.update(
            action="DELETE",
            reason="generated_cache",
            purpose="bytecode_or_pytest_cache",
            recoverability="regenerable",
        )
        return record
    if rel_norm.endswith(".lock") or name.endswith(".lock"):
        record.update(action="DELETE", reason="v1_run_lock", purpose="run_lock", recoverability="regenerable")
        return record
    if top in {"narrative", "shared", "tests", "prompts", "scripts", "config", "development"}:
        record.update(action="PRESERVE", reason="source_or_guide", purpose="repository_source")
        return record
    record.update(action="REVIEW", reason="unclassified", purpose="unknown")
    return record


def iter_inventory(vault: Path) -> list[dict]:
    vault = vault.resolve()
    rows: list[dict] = []
    seen: set[str] = set()

    def add(path: Path) -> None:
        rel = path.relative_to(vault).as_posix()
        if rel in seen or rel.startswith(".git/"):
            return
        seen.add(rel)
        row = classify(rel, vault)
        row["exists"] = path.exists()
        row["symlink_or_junction"] = is_reparse_point(path)
        canonical = canonical_under(path, vault)
        row["canonical_ok"] = canonical is not None
        if row["symlink_or_junction"] and row["action"] == "DELETE":
            row["action"] = "REVIEW"
            row["reason"] = "symlink_or_junction_not_auto_deleted"
        if not row["canonical_ok"] and row["action"] == "DELETE":
            row["action"] = "REVIEW"
            row["reason"] = "path_escape"
        rows.append(row)

    for child in sorted(vault.iterdir(), key=lambda p: p.name.lower()):
        if child.name == ".git":
            continue
        add(child)
        if child.is_dir() and not is_reparse_point(child):
            for dirpath, dirnames, filenames in os.walk(child):
                current = Path(dirpath)
                if is_reparse_point(current):
                    dirnames[:] = []
                    continue
                for name in list(dirnames):
                    add(current / name)
                for name in filenames:
                    add(current / name)
    rows.sort(key=lambda item: item["path"])
    return rows


def allowlisted(rel: str) -> bool:
    rel_norm = rel.replace("\\", "/")
    if rel_norm in DELETE_RELATIVE or rel_norm == "views.rar":
        return True
    top = rel_norm.split("/", 1)[0]
    return top in ALLOWLISTED_ROOTS or rel_norm.startswith("views/") or rel_norm.startswith("data/")


def archive_targets(vault: Path, archive_dir: Path, rows: list[dict]) -> list[str]:
    archive_dir.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    for row in rows:
        if row["action"] != "DELETE":
            continue
        src = vault / row["path"]
        if not src.exists() or src.is_dir():
            continue
        dest = archive_dir / row["path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        copied.append(row["path"])
    return copied


def delete_row(vault: Path, row: dict) -> dict:
    rel = row["path"]
    target = vault / rel
    result = {"path": rel, "deleted": False, "error": None}
    if row["action"] != "DELETE":
        result["error"] = "not_delete"
        return result
    if not allowlisted(rel):
        result["error"] = "not_allowlisted"
        return result
    if not target.exists():
        result["deleted"] = True
        result["error"] = "already_absent"
        return result
    if is_reparse_point(target):
        result["error"] = "symlink_or_junction"
        return result
    if canonical_under(target, vault) is None:
        result["error"] = "path_escape"
        return result
    try:
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        result["deleted"] = not target.exists()
        if not result["deleted"]:
            result["error"] = "still_present"
    except OSError as exc:
        result["error"] = f"{type(exc).__name__}:{exc}"
    return result


def write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inventory or purge v1 Narrative artifacts")
    parser.add_argument("--vault", type=Path, default=VAULT)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--confirm", action="store_true")
    parser.add_argument("--archive-dir", type=Path, default=None)
    parser.add_argument("--report", type=Path, default=None)
    args = parser.parse_args(argv)

    vault = args.vault.resolve()
    rows = iter_inventory(vault)
    delete_rows = [row for row in rows if row["action"] == "DELETE"]
    report = {
        "generated_at": utc_now(),
        "vault": str(vault),
        "mode": "execute" if args.execute else "dry_run",
        "counts": {
            "DELETE": sum(1 for row in rows if row["action"] == "DELETE"),
            "PRESERVE": sum(1 for row in rows if row["action"] == "PRESERVE"),
            "REVIEW": sum(1 for row in rows if row["action"] == "REVIEW"),
        },
        "inventory": rows,
        "deleted": [],
        "preserved_sample": [row["path"] for row in rows if row["action"] == "PRESERVE"][:40],
        "review": [row["path"] for row in rows if row["action"] == "REVIEW"],
        "archive_dir": None,
        "archived": [],
        "errors": [],
    }

    if not args.execute:
        if args.report:
            write_json(args.report, report)
        print(json.dumps({k: report[k] for k in ("mode", "counts", "review")}, indent=2))
        return 0

    if not args.confirm:
        print("destructive run requires --confirm", file=sys.stderr)
        return 2

    archive_dir = args.archive_dir
    if archive_dir is None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        archive_dir = vault.parent / "PKB_Narrative_v1_recovery_archive" / stamp
    archive_dir = archive_dir.resolve()
    try:
        archive_dir.relative_to(vault)
        print("archive directory must be outside the vault", file=sys.stderr)
        return 2
    except ValueError:
        pass

    report["archive_dir"] = str(archive_dir)
    report["archived"] = archive_targets(vault, archive_dir, delete_rows)

    # Delete files first, then empty generated directories.
    files = [row for row in delete_rows if row["type"] == "file"]
    dirs = sorted((row for row in delete_rows if row["type"] == "dir"), key=lambda r: r["path"].count("/"), reverse=True)
    for row in files + dirs:
        outcome = delete_row(vault, row)
        report["deleted"].append(outcome)
        if outcome["error"] and outcome["error"] not in {"already_absent"}:
            report["errors"].append(outcome)

    if args.report:
        write_json(args.report, report)
    write_json(archive_dir / "purge_report.json", report)
    print(json.dumps({"mode": "execute", "deleted": len(report["deleted"]), "errors": report["errors"]}, indent=2))
    return 1 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
