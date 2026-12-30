"""JSON/JSONL project store with staging commit and recovery."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

from narrative.schemas import TopicRecord


def read_json(path: Path, default):
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def append_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


class ProjectStore:
    def __init__(self, vault: Path, project_id: str):
        self.vault = vault
        self.project_id = project_id
        self.root = vault / "runtime" / "projects" / project_id
        self.runs = vault / "runtime" / "runs"
        self.views = vault / "views" / project_id

    def init(self) -> None:
        for path in (
            self.root / "topics",
            self.root / "revisions",
            self.root / "history",
            self.root / "pending",
            self.root / "snapshots",
            self.root / "evidence",
            self.root / "processing",
            self.root / "runs",
            self.runs,
            self.views / "topics",
        ):
            path.mkdir(parents=True, exist_ok=True)
        if not (self.root / "project_state.json").is_file():
            write_json(
                self.root / "project_state.json",
                {
                    "schema_version": "2.1",
                    "intermediate_schema_version": "2.2-incremental",
                    "project_id": self.project_id,
                    "next_topic_id": 1,
                    "next_revision_n": 1,
                    "next_evidence_n": 1,
                    "next_source_n": 1,
                    "next_item_n": 1,
                    "next_history_n": 1,
                    "next_relationship_n": 1,
                    "last_successful_run_id": None,
                    "source_index": {},
                    "processing_signatures": {},
                },
            )
        if not (self.root / "project_context.json").is_file():
            write_json(self.root / "project_context.json", empty_project_context(self.project_id))
        if not (self.root / "sources.json").is_file():
            write_json(self.root / "sources.json", {"sources": []})
        sqlite = self.vault / "data" / "narrative.sqlite"
        if sqlite.exists():
            raise RuntimeError("v2_init_must_not_use_sqlite")

    def state(self) -> dict:
        return read_json(self.root / "project_state.json", {})

    def save_state(self, state: dict) -> None:
        write_json(self.root / "project_state.json", state)

    def sources(self) -> dict:
        return read_json(self.root / "sources.json", {"sources": []})

    def save_sources(self, payload: dict) -> None:
        write_json(self.root / "sources.json", payload)

    def evidence(self) -> list[dict]:
        committed = read_jsonl(self.root / "evidence.jsonl")
        staged = read_jsonl(self.root / "evidence_staging.jsonl")
        by_id = {item["evidence_id"]: item for item in committed}
        for item in staged:
            by_id[item["evidence_id"]] = item
        return list(by_id.values())

    def stage_evidence(self, rows: list[dict]) -> None:
        existing = {item["evidence_id"] for item in self.evidence()}
        fresh = [item for item in rows if item.get("evidence_id") not in existing]
        if fresh:
            append_jsonl(self.root / "evidence_staging.jsonl", fresh)

    def commit_staged_evidence(self) -> None:
        staged = read_jsonl(self.root / "evidence_staging.jsonl")
        committed_ids = {item["evidence_id"] for item in read_jsonl(self.root / "evidence.jsonl")}
        fresh = [item for item in staged if item.get("evidence_id") not in committed_ids]
        if fresh:
            append_jsonl(self.root / "evidence.jsonl", fresh)
        staging = self.root / "evidence_staging.jsonl"
        if staging.is_file():
            staging.unlink()

    def topics(self) -> list[dict]:
        folder = self.root / "topics"
        if not folder.is_dir():
            return []
        records = []
        for path in sorted(folder.glob("topic_*.json")):
            records.append(json.loads(path.read_text(encoding="utf-8")))
        return records

    def topic(self, topic_id: int) -> dict | None:
        path = self.root / "topics" / f"topic_{topic_id}.json"
        if not path.is_file():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def snapshot_path(self, source_version_id: str) -> Path:
        return self.root / "snapshots" / f"{source_version_id}.txt"

    def write_snapshot(self, source_version_id: str, text: str) -> None:
        path = self.snapshot_path(source_version_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def read_snapshot(self, source_version_id: str) -> str:
        return self.snapshot_path(source_version_id).read_text(encoding="utf-8")

    def staging_dir(self, run_id: str) -> Path:
        path = self.runs / run_id / "staging"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def recover(self) -> None:
        if not self.runs.is_dir():
            return
        for run_dir in self.runs.iterdir():
            staging = run_dir / "staging"
            manifest = run_dir / "commit_manifest.json"
            if staging.is_dir() and not manifest.is_file():
                shutil.rmtree(staging, ignore_errors=True)

    def commit(self, run_id: str, staged: dict, crash_after: str | None = None) -> dict:
        staging = self.staging_dir(run_id)
        write_json(self.runs / run_id / "journal.json", {"run_id": run_id, "phase": "staging"})
        for rel, payload in staged.get("json_files", {}).items():
            write_json(staging / rel, payload)
        for rel, text in staged.get("text_files", {}).items():
            dest = staging / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(text, encoding="utf-8")
        if crash_after == "staging":
            raise RuntimeError("injected_crash_staging")
        for rel in staged.get("json_files", {}):
            src = staging / rel
            dest = self.root / rel if not rel.startswith("views/") else self.vault / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.replace(src, dest)
        for rel in staged.get("text_files", {}):
            src = staging / rel
            dest = self.vault / rel if rel.startswith("views/") else self.root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.replace(src, dest)
        if staged.get("evidence_append"):
            append_jsonl(self.root / "evidence.jsonl", staged["evidence_append"])
        if crash_after == "files":
            raise RuntimeError("injected_crash_files")
        manifest = staged["manifest"]
        write_json(self.runs / run_id / "commit_manifest.json", manifest)
        write_json(self.views / "manifest_latest.json", manifest)
        write_json(self.runs / run_id / "journal.json", {"run_id": run_id, "phase": "committed"})
        shutil.rmtree(staging, ignore_errors=True)
        return manifest

    def validate_topic_file(self, payload: dict) -> None:
        TopicRecord.model_validate(payload)

    def project_context(self) -> dict:
        return read_json(self.root / "project_context.json", empty_project_context(self.project_id))

    def save_project_context(self, payload: dict) -> None:
        write_json(self.root / "project_context.json", payload)

    def run_dir(self, run_id: str) -> Path:
        path = self.root / "runs" / run_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def working_context_path(self, run_id: str) -> Path:
        return self.run_dir(run_id) / "working_context.json"

    def latest_working_context(self) -> dict:
        runs = self.root / "runs"
        best = None
        best_revision = -1
        if runs.is_dir():
            for folder in runs.iterdir():
                path = folder / "working_context.json"
                if not path.is_file():
                    continue
                payload = read_json(path, empty_project_context(self.project_id))
                revision = int(payload.get("context_revision") or 0)
                if revision > best_revision:
                    best = payload
                    best_revision = revision
        if best is not None and best_revision > 0:
            return best
        return self.project_context()

    def load_working_context(self, run_id: str) -> dict:
        path = self.working_context_path(run_id)
        if path.is_file():
            return read_json(path, empty_project_context(self.project_id))
        seed = self.latest_working_context()
        write_json(path, seed)
        return seed

    def save_working_context(self, run_id: str, payload: dict) -> None:
        write_json(self.working_context_path(run_id), payload)

    def queue_path(self, run_id: str) -> Path:
        return self.run_dir(run_id) / "queue.json"

    def journal_path(self, run_id: str) -> Path:
        return self.run_dir(run_id) / "commit_journal.jsonl"

    def append_journal(self, run_id: str, row: dict) -> None:
        append_jsonl(self.journal_path(run_id), [row])

    def report_path(self, source_id: str, digest: str, contract: str) -> Path:
        safe = digest.replace("sha256:", "")
        return self.root / "processing" / source_id / f"{safe}_{contract}.json"

    def write_report(self, source_id: str, digest: str, contract: str, payload: dict) -> Path:
        path = self.report_path(source_id, digest, contract)
        if path.is_file():
            return path
        write_json(path, payload)
        return path

    def list_reports(self) -> list[dict]:
        folder = self.root / "processing"
        if not folder.is_dir():
            return []
        rows = []
        for path in sorted(folder.rglob("*.json")):
            rows.append(json.loads(path.read_text(encoding="utf-8")))
        return rows

    def history_dir(self, run_id: str) -> Path:
        path = self.root / "history" / run_id
        path.mkdir(parents=True, exist_ok=True)
        return path


def empty_project_context(project_id: str) -> dict:
    return {
        "schema_version": "2.2-incremental",
        "project_id": project_id,
        "context_revision": 0,
        "overview": {
            "summary": "",
            "evidence_ids": [],
            "coverage_note": "No sources processed yet.",
        },
        "knowledge_items": [],
        "open_questions": [],
        "history_change_ids": [],
        "processed_source_version_ids": [],
        "held_or_unprocessed_sources": [],
        "integration_history": [],
        "knowledge_relationships": [],
    }
