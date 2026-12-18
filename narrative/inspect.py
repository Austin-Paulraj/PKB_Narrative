"""Inspection helpers used by the CLI and the notebook."""

from __future__ import annotations

from pathlib import Path

from narrative.pipeline import Job, execute
from narrative.store import Store


def dry_run(job: Job) -> dict:
    job.dry_run = True
    return execute(job)


def topic_count(db_path: Path) -> int:
    if not Path(db_path).exists():
        return 0
    store = Store(Path(db_path))
    try:
        return store.count("topics")
    finally:
        store.close()
