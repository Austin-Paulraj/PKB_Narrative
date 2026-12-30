"""GitHub release preflight. Reports staging risks; does not push."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

VAULT = Path(__file__).resolve().parents[1]

ALLOW_PREFIXES = (
    "narrative/",
    "shared/",
    "prompts/",
    "schemas/",
    "tests/",
    "scripts/",
    "config/",
    "development/",
    ".obsidian/",
    "Agent.md",
    "PKB_Narrative_root.md",
    "Narrative_Inspect.ipynb",
    "pytest.ini",
    "requirements.txt",
    ".gitignore",
)

DENY_SUBSTRINGS = (
    "runtime/",
    "data/",
    "views/",
    "projects.local.json",
    ".env",
    "narrative.sqlite",
    "views.rar",
    "Austin_PKB_Copy",
    "tier_1/",
    "CURSOR_API_KEY",
    "projects.local.json",
)


def git(args: list[str]) -> str:
    completed = subprocess.run(
        ["git", *args],
        cwd=VAULT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return (completed.stdout or "") + (completed.stderr or "")


def allowed(path: str) -> bool:
    norm = path.replace("\\", "/")
    if any(bad in norm for bad in DENY_SUBSTRINGS):
        return False
    return any(norm == prefix.rstrip("/") or norm.startswith(prefix) for prefix in ALLOW_PREFIXES)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, default=VAULT / "development" / "v2" / "08_github_preflight.json")
    args = parser.parse_args(argv)
    tracked = [line.strip() for line in git(["ls-files"]).splitlines() if line.strip()]
    status = git(["status", "--porcelain"])
    ignored_runtime = git(["check-ignore", "-v", "runtime", "data", "views", "config/projects.local.json"])
    blocked = [path for path in tracked if not allowed(path)]
    report = {
        "tracked": tracked,
        "status": status,
        "ignored": ignored_runtime,
        "blocked_tracked": blocked,
        "remote": git(["remote", "-v"]).strip(),
        "branch": git(["branch", "--show-current"]).strip(),
        "head": git(["rev-parse", "HEAD"]).strip(),
        "ok": not blocked,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("ok", "blocked_tracked", "branch", "head")}, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
