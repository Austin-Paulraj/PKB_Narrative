"""Inspection helpers for the v2 CLI."""

from __future__ import annotations

from narrative.cli import inspect_cmd
from narrative.storage import ProjectStore
from narrative.config import VAULT


def dry_run(project_id: str) -> dict:
    return inspect_cmd(project_id)


def topic_count(project_id: str) -> int:
    return len(ProjectStore(VAULT, project_id).topics())
