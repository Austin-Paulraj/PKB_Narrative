"""Commands: backfill, refresh, add, prove, schedule."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from narrative.inspect import dry_run
from narrative.pipeline import Job, adapter_proven, execute
from shared.cursor_llm import AdapterBlocked, CursorAdapter
from shared.privacy import load_config

VAULT = Path(__file__).resolve().parents[1]
REPO = VAULT.parents[1]


def _config():
    return load_config(VAULT / "config" / "sources.json", REPO)


def _job(command: str, *, live: bool, dry: bool, only: Path | None, claim: dict | None) -> Job:
    return Job(
        command=command,
        config=_config(),
        db_path=VAULT / "data" / "narrative.sqlite",
        responder=CursorAdapter(),
        views_dir=VAULT / "views",
        vault=VAULT,
        dry_run=dry,
        only_path=only,
        manual_claim=claim,
        live=live,
        manifest_path=VAULT / "views" / "manifest_latest.json",
        audit_path=VAULT / "development" / "audit.md",
    )


def prove() -> dict:
    adapter = CursorAdapter()
    path = VAULT / "development" / "adapter_proof.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        payload = adapter.prove()
        payload.setdefault("proven", True)
        payload["shell"] = False
        payload["force"] = False
        payload["yolo"] = False
    except AdapterBlocked as exc:
        payload = {
            "proven": False,
            "reason": exc.reason,
            "shell": False,
            "force": adapter.force,
            "yolo": adapter.yolo,
        }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def schedule_dry_run(python_exe: Path | None = None) -> dict:
    python_exe = python_exe or Path(sys.executable)
    proven = adapter_proven(VAULT)
    command = (
        f'"{python_exe}" -m narrative refresh'
    )
    text = "\n".join([
        "# Daily narrative refresh",
        "",
        "The task is not registered.",
        "",
        f"Interpreter: `{python_exe}`",
        f"Working directory: `{VAULT}`",
        "Schedule: once a day, with no Cursor window required.",
        "",
        "Command:",
        "",
        "```",
        command,
        "```",
        "",
        "Registration command, not run by this dry run:",
        "",
        "```",
        f'schtasks /Create /TN PKB_Narrative_refresh /SC DAILY /ST 07:00 /TR "{command}"',
        "```",
        "",
        f"Registered: {'yes' if proven else 'no'}",
        f"Reason: {'adapter_proven' if proven else 'adapter_not_proven'}",
        "",
    ])
    path = VAULT / "development" / "daily_refresh.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return {"registered": proven, "path": str(path), "command": command}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="narrative")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("backfill", "refresh"):
        command = sub.add_parser(name)
        command.add_argument("--dry-run", action="store_true")
    add = sub.add_parser("add")
    add.add_argument("--source", required=True)
    add.add_argument("--claim")
    add.add_argument("--quote")
    add.add_argument("--status", default="proposed")
    sub.add_parser("prove")
    sub.add_parser("schedule")
    args = parser.parse_args(argv)
    if args.command == "prove":
        print(json.dumps(prove()))
        return 0
    if args.command == "schedule":
        print(json.dumps(schedule_dry_run()))
        return 0
    claim = None
    only = None
    if args.command == "add":
        only = Path(args.source)
        if args.claim and args.quote:
            claim = {
                "text": args.claim,
                "quote": args.quote,
                "status": args.status,
                "publication_value": True,
                "privacy": "internal",
                "title": args.claim[:80],
                "decision": "CREATE_TOPIC",
            }
    job = _job(
        "refresh" if args.command == "refresh" else "backfill" if args.command == "backfill" else "add",
        live=not getattr(args, "dry_run", False),
        dry=getattr(args, "dry_run", False),
        only=only,
        claim=claim,
    )
    if job.dry_run:
        result = dry_run(job)
    else:
        result = execute(job)
    print(json.dumps({key: result[key] for key in result if key != "files"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
