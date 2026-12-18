"""Drop topics that are not job-facing project work or Austin's own venture."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from narrative.render import render_views
from narrative.store import Store

DB = Path(r"C:\Austin\PKB_project\tier_2\PKB_Narrative\data\narrative.sqlite")
VIEWS = Path(r"C:\Austin\PKB_project\tier_2\PKB_Narrative\views")

# Deck-play loops, set-meta notes, a scraped fee fact, and generic
# license/README surveys. Project builds and the selling venture stay.
DELETE = {1, 2, 3, 89, 90, 121} | set(range(129, 162))


def main() -> None:
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    before = conn.execute("SELECT COUNT(*) FROM topics").fetchone()[0]
    present = {row[0] for row in conn.execute("SELECT id FROM topics")}
    delete_ids = sorted(present & DELETE)
    if not delete_ids:
        print("nothing_to_delete", before)
        return
    placeholders = ",".join("?" for _ in delete_ids)
    rev_ids = [
        row[0]
        for row in conn.execute(
            f"SELECT id FROM revisions WHERE topic_id IN ({placeholders})",
            delete_ids,
        )
    ]
    if rev_ids:
        rev_ph = ",".join("?" for _ in rev_ids)
        conn.execute(f"DELETE FROM publication_events WHERE revision_id IN ({rev_ph})", rev_ids)
        conn.execute(f"DELETE FROM revision_evidence WHERE revision_id IN ({rev_ph})", rev_ids)
    conn.execute(f"DELETE FROM topic_events WHERE topic_id IN ({placeholders})", delete_ids)
    conn.execute(f"DELETE FROM revisions WHERE topic_id IN ({placeholders})", delete_ids)
    conn.execute(f"DELETE FROM topics WHERE id IN ({placeholders})", delete_ids)
    conn.execute(
        """
        DELETE FROM events
        WHERE id NOT IN (SELECT event_id FROM topic_events)
        """
    )
    remaining = [row[0] for row in conn.execute("SELECT id FROM topics ORDER BY id")]
    mapping = {old: new for new, old in enumerate(remaining, start=1)}
    conn.execute("UPDATE topics SET id = id + 1000000")
    conn.execute("UPDATE revisions SET topic_id = topic_id + 1000000")
    conn.execute("UPDATE revision_evidence SET topic_id = topic_id + 1000000")
    conn.execute("UPDATE topic_events SET topic_id = topic_id + 1000000")
    for old, new in mapping.items():
        shifted = old + 1000000
        conn.execute("UPDATE topics SET id = ? WHERE id = ?", (new, shifted))
        conn.execute("UPDATE revisions SET topic_id = ? WHERE topic_id = ?", (new, shifted))
        conn.execute("UPDATE revision_evidence SET topic_id = ? WHERE topic_id = ?", (new, shifted))
        conn.execute("UPDATE topic_events SET topic_id = ? WHERE topic_id = ?", (new, shifted))
    conn.commit()
    store = Store(DB)
    try:
        render_views(store, VIEWS)
        after = store.count("topics")
    finally:
        store.close()
    print("deleted", len(delete_ids))
    print("remaining", after)
    print("before", before)


if __name__ == "__main__":
    main()
