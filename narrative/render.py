"""Markdown and CSV views generated from committed rows."""

from __future__ import annotations

import csv
from pathlib import Path

from narrative.store import Store


def render_views(store: Store, views_dir: Path) -> None:
    topics_dir = views_dir / "topics"
    public_dir = views_dir / "public"
    topics_dir.mkdir(parents=True, exist_ok=True)
    public_dir.mkdir(parents=True, exist_ok=True)
    for stale in topics_dir.glob("*.md"):
        stale.unlink()
    for stale in public_dir.glob("*.md"):
        stale.unlink()
    rows = store.conn.execute(
        """
        SELECT t.id AS topic_id, t.title, r.id AS revision_id, r.revision_number, r.status,
               r.body, r.validity, e.privacy_label, e.quote, s.canonical_path, v.content_hash
        FROM topics t
        JOIN revisions r ON r.topic_id = t.id
        JOIN revision_evidence e ON e.revision_id = r.id
        JOIN sources s ON s.id = e.source_id
        JOIN source_versions v ON v.id = e.version_id
        ORDER BY t.id, r.revision_number DESC, e.id
        """
    ).fetchall()
    latest: dict[int, dict] = {}
    for row in rows:
        if row["privacy_label"] in ("restricted", "unknown"):
            continue
        if row["validity"] != "current":
            continue
        latest.setdefault(int(row["topic_id"]), row)
    csv_path = views_dir / "topics.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["topic_id", "revision_id", "title", "status", "validity", "privacy"])
        for topic_id, row in latest.items():
            writer.writerow([
                topic_id, row["revision_id"], row["title"], row["status"], row["validity"], row["privacy_label"],
            ])
            if row["privacy_label"] in ("restricted", "unknown"):
                continue
            body = "\n".join([
                f"# {row['title']}",
                "",
                f"Topic: {topic_id} | Revision: {row['revision_number']} | Status: {row['status']}",
                "",
                row["body"].rstrip(),
                "",
                "## Sources",
                f"- [S1] `{row['canonical_path']}`, hash `{row['content_hash']}`",
                "",
            ])
            (topics_dir / f"{topic_id}.md").write_text(body, encoding="utf-8")
            if row["privacy_label"] == "public_approved" and row["validity"] == "current":
                (public_dir / f"{topic_id}.md").write_text(body, encoding="utf-8")
