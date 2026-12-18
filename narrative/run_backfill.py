"""One historical backfill, then a no-change confirmation. Counts only."""

from __future__ import annotations

from narrative.cli import VAULT, _job
from narrative.pipeline import execute
from narrative.store import Store


def main() -> int:
    progress = VAULT / "development" / "backfill_progress.txt"
    progress.parent.mkdir(parents=True, exist_ok=True)
    fails = 0
    for index in range(40):
        result = execute(_job("backfill", live=True, dry=False, only=None, claim=None))
        status = result.get("status")
        line = (
            f"{index} {status} topics={result.get('topics')} "
            f"revisions={result.get('revisions')} rejections={result.get('rejections')} "
            f"holds={result.get('holds')}\n"
        )
        with progress.open("a", encoding="utf-8") as handle:
            handle.write(line)
        if status == "success_no_changes":
            break
        if status == "failed_or_partial":
            fails += 1
            if fails >= 3:
                break
        elif status != "success_with_changes":
            break
        else:
            fails = 0
    _audit()
    return 0


def _audit() -> None:
    db = VAULT / "data" / "narrative.sqlite"
    path = VAULT / "development" / "audit.md"
    if not db.is_file():
        path.write_text("# Narrative backfill audit\n\nNo database was written.\n", encoding="utf-8")
        return
    store = Store(db)
    try:
        reasons = store.conn.execute(
            "SELECT reason, COUNT(*) AS n FROM rejections GROUP BY reason ORDER BY n DESC"
        ).fetchall()
        labels = store.conn.execute(
            "SELECT privacy_label, COUNT(*) AS n FROM sources GROUP BY privacy_label"
        ).fetchall()
        lines = [
            "# Narrative backfill audit",
            "",
            "Counts only. Source passages are not copied here.",
            "",
            f"- topics: {store.count('topics')}",
            f"- revisions: {store.count('revisions')}",
            f"- events: {store.count('events')}",
            f"- sources: {store.count('sources')}",
            f"- holds: {store.count('holds')}",
            f"- rejections: {store.count('rejections')}",
            "",
            "Privacy labels:",
        ]
        for row in labels:
            lines.append(f"- {row['privacy_label']}: {row['n']}")
        lines.append("")
        lines.append("Rejection reasons:")
        for row in reasons:
            lines.append(f"- {row['reason']}: {row['n']}")
        lines.append("")
        path.write_text("\n".join(lines), encoding="utf-8")
    finally:
        store.close()


if __name__ == "__main__":
    raise SystemExit(main())
