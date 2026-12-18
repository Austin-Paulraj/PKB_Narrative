"""Find allowlisted files. Excluded directories are not opened."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from shared.privacy import SourceConfig, is_excluded


@dataclass(frozen=True)
class FoundFile:
    path: Path
    project: str
    kind: str


def _project_name(path: Path, root: Path) -> str:
    try:
        rel = path.resolve().relative_to(root.resolve())
    except ValueError:
        return path.parent.name
    return rel.parts[0] if rel.parts else root.name


def _walk_md(root: Path, config: SourceConfig):
    if not root.exists():
        return
    exclude = {name.lower() for name in config.exclude_dir_names}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name.lower() not in exclude and name != "PKB_Narrative"]
        current = Path(dirpath)
        if is_excluded(current, config):
            dirnames[:] = []
            continue
        for name in filenames:
            if name.lower().endswith(".md"):
                yield current / name


def discover(config: SourceConfig) -> list[FoundFile]:
    found: list[FoundFile] = []
    seen: set[Path] = set()

    def add(path: Path, project: str, kind: str) -> None:
        if not path.is_file() or path.is_symlink():
            return
        resolved = path.resolve()
        if resolved in seen or is_excluded(resolved, config):
            return
        seen.add(resolved)
        found.append(FoundFile(resolved, project, kind))

    if config.pdj_root.exists():
        for path in _walk_md(config.pdj_root, config):
            add(path, _project_name(path, config.pdj_root), "pdj")

    for path in config.charter_files:
        if path.is_file():
            add(path, path.parent.name, "charter")

    if config.tier2_root.exists():
        for project_dir in sorted(config.tier2_root.iterdir()):
            if not project_dir.is_dir() or project_dir.name == "PKB_Narrative":
                continue
            if project_dir.name.lower() in {n.lower() for n in config.exclude_dir_names}:
                continue
            agent = project_dir / "Agent.md"
            add(agent, project_dir.name, "charter")
            for root_md in project_dir.glob("*_root.md"):
                add(root_md, project_dir.name, "charter")
            development = project_dir / "development"
            if development.is_dir():
                for path in _walk_md(development, config):
                    add(path, project_dir.name, "development")
            for path in project_dir.glob("*transcript*.md"):
                add(path, project_dir.name, "transcript")
            for path in project_dir.glob("*export*.json"):
                add(path, project_dir.name, "transcript")

    found.sort(key=lambda item: str(item.path).lower())
    return found


def transcript_count(files: list[FoundFile]) -> int:
    return sum(1 for item in files if item.kind == "transcript")
