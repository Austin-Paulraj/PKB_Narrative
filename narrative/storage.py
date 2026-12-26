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
            self.runs,
            self.views / "topics",
        ):
            path.mkdir(parents=True, exist_ok=True)
        if not (self.root / "project_state.json").is_file():
            write_json(
                self.root / "project_state.json",
                {
                    "schema_version": "2.1",
                    "project_id": self.project_id,
                    "next_topic_id": 1,
                    "next_revision_n": 1,
                    "next_evidence_n": 1,
                    "next_source_n": 1,
                    "last_successful_run_id": None,
                    "source_index": {},
                },
            )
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
        return read_jsonl(self.root / "evidence.jsonl")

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
