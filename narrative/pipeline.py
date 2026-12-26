"""Run controller. Scheduling stays disabled. SQLite is not used."""

from __future__ import annotations

import os
import uuid
from pathlib import Path

from narrative.config import ProjectConfig, load_project
from narrative.graph import build_graph
from narrative.storage import ProjectStore
from shared.cursor_llm import AdapterBlocked, CursorAdapter


class LockBusy(Exception):
    pass


class RunLock:
    def __init__(self, path: Path):
        self.path = path
        self._fd: int | None = None

    def __enter__(self) -> "RunLock":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise LockBusy() from exc
        os.write(self._fd, str(os.getpid()).encode())
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._fd is not None:
            os.close(self._fd)
            self.path.unlink(missing_ok=True)
            self._fd = None


def init_runtime(vault: Path, project_id: str) -> ProjectStore:
    store = ProjectStore(vault, project_id)
    store.init()
    sqlite = vault / "data" / "narrative.sqlite"
    if sqlite.exists():
        raise RuntimeError("sqlite_must_not_exist")
    return store


def run_project(
    project_id: str,
    *,
    mode: str = "incremental",
    responder=None,
    vault: Path | None = None,
    config: ProjectConfig | None = None,
    crash_after: str | None = None,
    live: bool = False,
) -> dict:
    config = config or load_project(project_id)
    vault = vault or config.vault
    store = init_runtime(vault, config.project_id)
    if live and responder is None:
        proof = vault / "development" / "v2" / "02_cursor_adapter_proof.json"
        proven = False
        if proof.is_file():
            import json

            proven = bool(json.loads(proof.read_text(encoding="utf-8")).get("proven"))
        if not proven:
            return {"status": "blocked_policy", "reason": "adapter_not_proven", "writes": 0}
        responder = CursorAdapter()
    lock_path = vault / "runtime" / "projects" / config.project_id / "run.lock"
    run_id = "run_" + uuid.uuid4().hex[:12]
    graph = build_graph()
    try:
        with RunLock(lock_path):
            state = graph.invoke(
                {
                    "config": config,
                    "store": store,
                    "responder": responder,
                    "run_id": run_id,
                    "mode": mode,
                    "crash_after": crash_after,
                    "trace": [],
                    "repair_used": False,
                }
            )
    except LockBusy:
        return {"status": "failed_execution", "reason": "overlap_lock", "writes": 0}
    except AdapterBlocked as exc:
        return {"status": "blocked_policy", "reason": exc.reason, "writes": 0}
    except Exception as exc:
        return {"status": "failed_execution", "reason": f"{type(exc).__name__}:{exc}", "run_id": run_id}
    result = state.get("result") or {"status": "failed_execution", "reason": "missing_result"}
    result["trace"] = state.get("trace") or []
    result["n2"] = {
        "decisions": (state.get("n2") or {}).get("decisions") or [],
        "unresolved": (state.get("n2") or {}).get("unresolved") or [],
    }
    result["n4_accepted"] = len((state.get("n4") or {}).get("events") or [])
    result["n4_rejected"] = (state.get("n4") or {}).get("rejected_candidates") or []
    result["n6"] = {
        "decisions": (state.get("n6") or {}).get("topic_decisions") or [],
        "pending": (state.get("n6") or {}).get("pending") or [],
    }
    result["n8"] = (state.get("n8") or {}).get("validation_results") or []
    return result
