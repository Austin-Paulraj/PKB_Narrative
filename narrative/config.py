"""Load one selected project config. Absolute vault paths stay local."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

VAULT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class ProjectConfig:
    project_id: str
    pkb_root: Path
    tier2_root: Path
    pdj_chapter: Path | None
    include_globs: tuple[str, ...]
    exclude_dir_names: frozenset[str]
    exclude_substrings: tuple[str, ...]
    entry_files: tuple[str, ...]
    unsupported_suffixes: tuple[str, ...]
    external_sources: str
    max_reference_depth: int
    max_references_per_run: int
    max_bytes: int
    vault: Path

    def allowed_roots(self) -> tuple[Path, ...]:
        roots = [self.tier2_root]
        if self.pdj_chapter is not None:
            roots.append(self.pdj_chapter)
        return tuple(roots)


def _resolve(pkb_root: Path, value: str | None) -> Path | None:
    if not value:
        return None
    path = Path(value)
    if path.is_absolute():
        return path.resolve()
    return (pkb_root / value).resolve()


def load_projects_file(path: Path | None = None) -> dict:
    local = VAULT / "config" / "projects.local.json"
    example = VAULT / "config" / "projects.example.json"
    chosen = path or (local if local.is_file() else example)
    return json.loads(chosen.read_text(encoding="utf-8"))


def load_project(project_id: str | None = None, path: Path | None = None) -> ProjectConfig:
    raw = load_projects_file(path)
    selected = project_id or raw["selected_project_id"]
    if selected not in raw["projects"]:
        raise ValueError(f"unknown_project:{selected}")
    item = raw["projects"][selected]
    vault = VAULT
    pkb_root = _resolve(vault, raw.get("pkb_root", "../.."))
    assert pkb_root is not None
    tier2 = _resolve(pkb_root, item["tier2_root"])
    pdj = _resolve(pkb_root, item.get("pdj_chapter"))
    if tier2 is None or not tier2.exists():
        raise ValueError("missing_tier2_root")
    if pdj is not None and not pdj.exists():
        raise ValueError("missing_pdj_chapter")
    return ProjectConfig(
        project_id=item["project_id"],
        pkb_root=pkb_root,
        tier2_root=tier2,
        pdj_chapter=pdj,
        include_globs=tuple(item.get("include_globs", ["Agent.md", "*_root.md", "development/**/*.md"])),
        exclude_dir_names=frozenset(item.get("exclude_dir_names", [])),
        exclude_substrings=tuple(item.get("exclude_substrings", [])),
        entry_files=tuple(item.get("entry_files", [])),
        unsupported_suffixes=tuple(item.get("unsupported_suffixes", [".pdf", ".png", ".jpg"])),
        external_sources=raw.get("external_sources", "review"),
        max_reference_depth=int(raw.get("max_reference_depth", 2)),
        max_references_per_run=int(raw.get("max_references_per_run", 30)),
        max_bytes=int(raw.get("max_bytes", 200_000)),
        vault=vault,
    )


def load_runtime() -> dict:
    path = VAULT / "config" / "runtime.json"
    if not path.is_file():
        return {"schema_version": "2.1", "schedule_enabled": False}
    return json.loads(path.read_text(encoding="utf-8"))
