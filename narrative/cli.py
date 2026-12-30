"""v2 CLI: inspect, prove-adapter, purge, backfill, refresh, replay, render, audit."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from narrative.config import VAULT, load_project
from narrative.nodes import discover_entries, n1_select, prompt_hashes
from narrative.pipeline import init_runtime, run_project
from narrative.render import write_views
from narrative.storage import ProjectStore
from scripts.purge_v1_artifacts import main as purge_main
from shared.cursor_llm import AdapterBlocked, CursorAdapter, adapter_available


def status_cmd(project_id: str) -> dict:
    config = load_project(project_id)
    store = ProjectStore(VAULT, config.project_id)
    store.init()
    lock_path = VAULT / "runtime" / "projects" / config.project_id / "run.lock"
    context = store.project_context()
    return {
        "status": "status",
        "project_id": config.project_id,
        "last_successful_run_id": store.state().get("last_successful_run_id"),
        "context_revision": context.get("context_revision"),
        "knowledge_items": len(context.get("knowledge_items") or []),
        "topics": len(store.topics()),
        "lock_present": lock_path.is_file(),
        "api_key_env": "CURSOR_API_KEY",
    }


def inspect_cmd(project_id: str) -> dict:
    config = load_project(project_id)
    store = ProjectStore(VAULT, config.project_id)
    files = [str(path) for path in discover_entries(config)]
    n1 = n1_select(config, store, "incremental")
    return {
        "status": "inspect",
        "project_id": config.project_id,
        "files": files,
        "changed": [item["path"] for item in n1["changed_entries"]],
        "holds": n1["holds"],
        "writes": 0,
        "model_calls": 0,
    }


def prove_adapter() -> dict:
    path = VAULT / "development" / "v2" / "02_cursor_adapter_proof.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    available, reason = adapter_available()
    adapter = CursorAdapter()
    payload = {
        "proven": False,
        "shell": False,
        "force": False,
        "yolo": False,
        "cli_available": available,
        "cli_reason": reason,
    }
    try:
        small = adapter.complete_json("N0", 'Reply with only this JSON object and nothing else: {"status":"ok"}', {})
        payload["small_json"] = small
        n4_prompt = (
            'Return only this JSON object: {"claims":[],"unresolved_questions":[],"extraction_notes":"probe"}'
        )
        payload["n4_shaped"] = adapter.complete_json("N4", n4_prompt, {})
        try:
            adapter.complete_json("N0", "this is not json", {})
            payload["malformed_handled"] = False
        except Exception as exc:
            payload["malformed_handled"] = True
            payload["malformed_error"] = type(exc).__name__
        payload["proven"] = small.get("status") == "ok" and isinstance(payload["n4_shaped"], dict)
        payload["timeout_configured_seconds"] = 600
        payload["no_tools"] = True
        payload["workspace"] = "empty_temp"
        payload["api_key_env"] = "CURSOR_API_KEY"
    except AdapterBlocked as exc:
        payload["reason"] = exc.reason
    except Exception as exc:
        payload["reason"] = f"{type(exc).__name__}:{exc}"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def render_cmd(project_id: str) -> dict:
    store = ProjectStore(VAULT, project_id)
    hashes = write_views(VAULT, project_id, store.topics(), store.evidence(), store.sources().get("sources") or [])
    return {"status": "rendered", "hashes": hashes}


def audit_cmd(project_id: str) -> dict:
    store = ProjectStore(VAULT, project_id)
    topics = store.topics()
    return {
        "project_id": project_id,
        "topics": len(topics),
        "evidence": len(store.evidence()),
        "titles": [item["title"] for item in topics],
        "prompt_hashes": prompt_hashes(VAULT),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="narrative")
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect")
    inspect.add_argument("--project", required=True)
    status = sub.add_parser("status")
    status.add_argument("--project", required=True)
    resume = sub.add_parser("resume")
    resume.add_argument("--run-id", required=True)
    resume.add_argument("--project", required=True)
    sub.add_parser("prove-adapter")
    purge = sub.add_parser("purge")
    purge.add_argument("--execute", action="store_true")
    purge.add_argument("--confirm", action="store_true")
    for name in ("backfill", "refresh", "replay"):
        command = sub.add_parser(name)
        command.add_argument("--project", required=True)
        command.add_argument("--dry-run", action="store_true")
    render = sub.add_parser("render")
    render.add_argument("--project", required=True)
    audit = sub.add_parser("audit")
    audit.add_argument("--project", required=True)
    args = parser.parse_args(argv)

    if args.command == "inspect":
        print(json.dumps(inspect_cmd(args.project), indent=2))
        return 0
    if args.command == "status":
        print(json.dumps(status_cmd(args.project), indent=2))
        return 0
    if args.command == "resume":
        result = run_project(args.project, mode="incremental", live=True, run_id=args.run_id)
        print(json.dumps(result, indent=2, default=str))
        return 0 if str(result.get("status", "")).startswith("success") else 1
    if args.command == "prove-adapter":
        print(json.dumps(prove_adapter(), indent=2))
        return 0
    if args.command == "purge":
        argv_purge = []
        if args.execute:
            argv_purge.append("--execute")
        if args.confirm:
            argv_purge.append("--confirm")
        return purge_main(argv_purge)
    if args.command in {"backfill", "refresh", "replay"}:
        if args.dry_run:
            print(json.dumps(inspect_cmd(args.project), indent=2))
            return 0
        mode = "initial_backfill" if args.command == "backfill" else "incremental"
        if args.command == "replay":
            mode = "retry"
        result = run_project(args.project, mode=mode, live=True)
        print(json.dumps(result, indent=2, default=str))
        return 0 if str(result.get("status", "")).startswith("success") else 1
    if args.command == "render":
        print(json.dumps(render_cmd(args.project), indent=2))
        return 0
    if args.command == "audit":
        print(json.dumps(audit_cmd(args.project), indent=2))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
