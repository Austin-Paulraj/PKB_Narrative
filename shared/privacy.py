"""Path allowlist. Decisions here happen before any model call."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SourceConfig:
    repo_root: Path
    pdj_root: Path
    charter_files: tuple[Path, ...]
    tier2_root: Path
    exclude_dir_names: frozenset[str]
    exclude_substrings: tuple[str, ...]
    max_bytes: int

    def roots(self) -> tuple[Path, ...]:
        return (self.pdj_root, self.tier2_root, self.repo_root)


def load_config(path: Path, repo_root: Path) -> SourceConfig:
    import json

    raw = json.loads(path.read_text(encoding="utf-8"))

    def abspath(rel: str) -> Path:
        candidate = Path(rel)
        if candidate.is_absolute():
            return candidate
        return (repo_root / rel).resolve()

    return SourceConfig(
        repo_root=repo_root.resolve(),
        pdj_root=abspath(raw["pdj_root"]),
        charter_files=tuple(abspath(item) for item in raw.get("charter_files", [])),
        tier2_root=abspath(raw["tier2_root"]),
        exclude_dir_names=frozenset(raw.get("exclude_dir_names", [])),
        exclude_substrings=tuple(raw.get("exclude_substrings", [])),
        max_bytes=int(raw.get("max_bytes", 200_000)),
    )


def is_excluded(path: Path, config: SourceConfig) -> bool:
    relative = None
    for root in (config.pdj_root, config.tier2_root):
        try:
            relative = path.resolve().relative_to(root.resolve())
            break
        except (ValueError, OSError):
            continue
    if relative is None:
        return False
    parts = {part.lower() for part in relative.parts}
    if parts & {name.lower() for name in config.exclude_dir_names}:
        return True
    text = str(relative).replace("/", "\\").lower()
    for needle in config.exclude_substrings:
        if needle.replace("/", "\\").lower() in text:
            return True
    return False


def within_root(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except (ValueError, OSError):
        return False
    return True


def guard_before_model(path: Path, config: SourceConfig) -> str:
    """Return 'eligible' or a reason. Does not read file bytes and does not call a model."""
    try:
        if path.is_symlink():
            return "symlink_rejected"
        resolved = path.resolve()
    except OSError:
        return "outside_allowlist"
    if any(part == ".." for part in path.parts):
        return "traversal_rejected"
    in_pdj = within_root(resolved, config.pdj_root)
    in_tier2 = within_root(resolved, config.tier2_root)
    in_charter = resolved in {item.resolve() for item in config.charter_files}
    if not (in_pdj or in_tier2 or in_charter):
        return "outside_allowlist"
    if is_excluded(resolved, config):
        return "excluded_path"
    try:
        size = resolved.stat().st_size
    except OSError:
        return "unreadable"
    if size > config.max_bytes:
        return "skipped_too_large"
    return "eligible"
