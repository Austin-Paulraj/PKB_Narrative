"""SQLite is the narrative store. Views are generated from it."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


SCHEMA = """
CREATE TABLE IF NOT EXISTS sources (
  id INTEGER PRIMARY KEY,
  project TEXT NOT NULL,
  canonical_path TEXT NOT NULL UNIQUE,
  privacy_label TEXT NOT NULL DEFAULT 'unknown',
  first_seen TEXT NOT NULL,
  last_seen TEXT NOT NULL,
  removed INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS source_paths (
  id INTEGER PRIMARY KEY,
  source_id INTEGER NOT NULL,
  path TEXT NOT NULL,
  seen_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS source_versions (
  id INTEGER PRIMARY KEY,
  source_id INTEGER NOT NULL,
  content_hash TEXT NOT NULL,
  observed_at TEXT NOT NULL,
  locator TEXT
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY,
  event_key TEXT,
  summary TEXT NOT NULL,
  status TEXT NOT NULL,
  source_id INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS topics (
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  description TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS revisions (
  id INTEGER PRIMARY KEY,
  topic_id INTEGER NOT NULL,
  revision_number INTEGER NOT NULL,
  status TEXT NOT NULL,
  body TEXT NOT NULL,
  prompt_hash TEXT NOT NULL,
  created_at TEXT NOT NULL,
  validity TEXT NOT NULL DEFAULT 'current'
);
CREATE TABLE IF NOT EXISTS revision_evidence (
  id INTEGER PRIMARY KEY,
  revision_id INTEGER NOT NULL,
  topic_id INTEGER NOT NULL,
  event_id INTEGER NOT NULL,
  source_id INTEGER NOT NULL,
  version_id INTEGER NOT NULL,
  quote TEXT NOT NULL,
  claim_norm TEXT NOT NULL,
  privacy_label TEXT NOT NULL,
  UNIQUE (topic_id, quote, source_id)
);
CREATE TABLE IF NOT EXISTS topic_events (
  topic_id INTEGER NOT NULL,
  event_id INTEGER NOT NULL,
  UNIQUE (topic_id, event_id)
);
CREATE TABLE IF NOT EXISTS runs (
  id TEXT PRIMARY KEY,
  command TEXT NOT NULL,
  status TEXT NOT NULL,
  prompt_hash TEXT,
  started_at TEXT NOT NULL,
  finished_at TEXT,
  manifest_json TEXT
);
CREATE TABLE IF NOT EXISTS source_processing_state (
  source_id INTEGER PRIMARY KEY,
  last_hash TEXT,
  last_run_id TEXT,
  outcome TEXT NOT NULL,
  detail TEXT
);
CREATE TABLE IF NOT EXISTS holds (
  id INTEGER PRIMARY KEY,
  run_id TEXT NOT NULL,
  source_path TEXT NOT NULL,
  reason TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS rejections (
  id INTEGER PRIMARY KEY,
  run_id TEXT NOT NULL,
  source_path TEXT NOT NULL,
  reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS publication_events (
  id INTEGER PRIMARY KEY,
  revision_id INTEGER NOT NULL,
  published INTEGER NOT NULL DEFAULT 0
);
"""


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def close(self) -> None:
        self.conn.close()

    def start_run(self, run_id: str, command: str, prompt_hash: str) -> None:
        self.conn.execute(
            "INSERT INTO runs (id, command, status, prompt_hash, started_at) VALUES (?, ?, ?, ?, ?)",
            (run_id, command, "running", prompt_hash, now()),
        )
        self.conn.commit()

    def finish_run(self, run_id: str, status: str, manifest: dict | None, publish: bool) -> None:
        payload = json.dumps(manifest) if manifest is not None else None
        self.conn.execute(
            "UPDATE runs SET status = ?, finished_at = ?, manifest_json = ? WHERE id = ?",
            (status, now(), payload if publish else None, run_id),
        )
        self.conn.commit()

    def upsert_source(self, project: str, path: str, privacy: str) -> int:
        row = self.conn.execute("SELECT id FROM sources WHERE canonical_path = ?", (path,)).fetchone()
        stamp = now()
        if row:
            self.conn.execute(
                "UPDATE sources SET last_seen = ?, removed = 0, privacy_label = ? WHERE id = ?",
                (stamp, privacy, row["id"]),
            )
            source_id = row["id"]
        else:
            cur = self.conn.execute(
                "INSERT INTO sources (project, canonical_path, privacy_label, first_seen, last_seen) VALUES (?, ?, ?, ?, ?)",
                (project, path, privacy, stamp, stamp),
            )
            source_id = int(cur.lastrowid)
        self.conn.execute(
            "INSERT INTO source_paths (source_id, path, seen_at) VALUES (?, ?, ?)",
            (source_id, path, stamp),
        )
        return source_id

    def add_version(self, source_id: int, content_hash: str, locator: str) -> int:
        cur = self.conn.execute(
            "INSERT INTO source_versions (source_id, content_hash, observed_at, locator) VALUES (?, ?, ?, ?)",
            (source_id, content_hash, now(), locator),
        )
        return int(cur.lastrowid)

    def state_for(self, source_id: int):
        return self.conn.execute(
            "SELECT * FROM source_processing_state WHERE source_id = ?", (source_id,)
        ).fetchone()

    def set_state(self, source_id: int, content_hash: str, run_id: str, outcome: str, detail: str = "") -> None:
        self.conn.execute(
            """
            INSERT INTO source_processing_state (source_id, last_hash, last_run_id, outcome, detail)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(source_id) DO UPDATE SET
              last_hash = excluded.last_hash,
              last_run_id = excluded.last_run_id,
              outcome = excluded.outcome,
              detail = excluded.detail
            """,
            (source_id, content_hash, run_id, outcome, detail),
        )

    def get_or_create_event(self, event_key: str, summary: str, status: str, source_id: int) -> int:
        if event_key:
            row = self.conn.execute("SELECT id FROM events WHERE event_key = ?", (event_key,)).fetchone()
            if row:
                return int(row["id"])
        cur = self.conn.execute(
            "INSERT INTO events (event_key, summary, status, source_id) VALUES (?, ?, ?, ?)",
            (event_key, summary[:240], status, source_id),
        )
        return int(cur.lastrowid)

    def quote_topic(self, quote: str):
        return self.conn.execute(
            "SELECT topic_id, revision_id FROM revision_evidence WHERE quote = ? ORDER BY id LIMIT 1",
            (quote,),
        ).fetchone()

    def claim_topic(self, claim_norm: str):
        return self.conn.execute(
            "SELECT topic_id FROM revision_evidence WHERE claim_norm = ? ORDER BY id LIMIT 1",
            (claim_norm,),
        ).fetchone()

    def candidates(self, claim_text: str, limit: int = 8) -> list[dict]:
        words = [word for word in claim_text.casefold().split() if len(word) > 3][:8]
        if not words:
            return []
        clauses = " OR ".join("lower(title) LIKE ?" for _ in words)
        params = [f"%{word}%" for word in words]
        rows = self.conn.execute(
            f"SELECT id, title, description FROM topics WHERE {clauses} LIMIT ?",
            (*params, limit),
        ).fetchall()
        return [{"id": row["id"], "title": row["title"], "description": row["description"]} for row in rows]

    def topic_exists(self, topic_id: int) -> bool:
        row = self.conn.execute("SELECT 1 FROM topics WHERE id = ?", (topic_id,)).fetchone()
        return row is not None

    def create_topic(self, title: str, description: str) -> int:
        cur = self.conn.execute(
            "INSERT INTO topics (title, description) VALUES (?, ?)",
            (title[:120], description[:500]),
        )
        return int(cur.lastrowid)

    def next_revision_number(self, topic_id: int) -> int:
        row = self.conn.execute(
            "SELECT COALESCE(MAX(revision_number), 0) AS n FROM revisions WHERE topic_id = ?",
            (topic_id,),
        ).fetchone()
        return int(row["n"]) + 1

    def add_revision(self, topic_id: int, status: str, body: str, prompt_hash: str) -> tuple[int, int]:
        number = self.next_revision_number(topic_id)
        cur = self.conn.execute(
            """
            INSERT INTO revisions (topic_id, revision_number, status, body, prompt_hash, created_at, validity)
            VALUES (?, ?, ?, ?, ?, ?, 'current')
            """,
            (topic_id, number, status, body, prompt_hash, now()),
        )
        return int(cur.lastrowid), number

    def add_evidence(self, revision_id: int, topic_id: int, event_id: int, source_id: int, version_id: int, quote: str, claim_norm: str, privacy: str) -> None:
        self.conn.execute(
            """
            INSERT OR IGNORE INTO revision_evidence
            (revision_id, topic_id, event_id, source_id, version_id, quote, claim_norm, privacy_label)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (revision_id, topic_id, event_id, source_id, version_id, quote[:400], claim_norm, privacy),
        )
        self.conn.execute(
            "INSERT OR IGNORE INTO topic_events (topic_id, event_id) VALUES (?, ?)",
            (topic_id, event_id),
        )

    def link_existing_quote(self, quote: str, source_id: int, version_id: int) -> None:
        row = self.quote_topic(quote)
        if not row:
            return
        self.conn.execute(
            """
            INSERT INTO revision_evidence
            (revision_id, topic_id, event_id, source_id, version_id, quote, claim_norm, privacy_label)
            SELECT revision_id, topic_id, event_id, ?, ?, quote, claim_norm, privacy_label
            FROM revision_evidence WHERE quote = ? AND source_id != ? LIMIT 1
            """,
            (source_id, version_id, quote, source_id),
        )

    def reject(self, run_id: str, path: str, reason: str) -> None:
        self.conn.execute(
            "INSERT INTO rejections (run_id, source_path, reason) VALUES (?, ?, ?)",
            (run_id, path, reason),
        )

    def hold(self, run_id: str, path: str, reason: str) -> None:
        self.conn.execute(
            "INSERT INTO holds (run_id, source_path, reason, created_at) VALUES (?, ?, ?, ?)",
            (run_id, path, reason, now()),
        )

    def active_sources(self) -> list[sqlite3.Row]:
        return self.conn.execute("SELECT * FROM sources WHERE removed = 0").fetchall()

    def source_by_hash(self, content_hash: str):
        return self.conn.execute(
            """
            SELECT s.* FROM sources s
            JOIN source_versions v ON v.source_id = s.id
            WHERE v.content_hash = ? AND s.removed = 0
            ORDER BY v.id DESC LIMIT 1
            """,
            (content_hash,),
        ).fetchone()

    def rename_source(self, source_id: int, new_path: str) -> None:
        self.conn.execute(
            "UPDATE sources SET canonical_path = ?, last_seen = ? WHERE id = ?",
            (new_path, now(), source_id),
        )
        self.conn.execute(
            "INSERT INTO source_paths (source_id, path, seen_at) VALUES (?, ?, ?)",
            (source_id, new_path, now()),
        )

    def mark_removed(self, source_id: int) -> None:
        self.conn.execute("UPDATE sources SET removed = 1, last_seen = ? WHERE id = ?", (now(), source_id))
        self.conn.execute(
            """
            UPDATE revisions SET validity = 'needs_review'
            WHERE validity = 'current' AND id IN (
              SELECT revision_id FROM revision_evidence WHERE source_id = ?
            )
            """,
            (source_id,),
        )

    def flag_missing_quotes(self, source_id: int, full_text: str) -> int:
        rows = self.conn.execute(
            """
            SELECT r.id AS revision_id, e.quote FROM revision_evidence e
            JOIN revisions r ON r.id = e.revision_id
            WHERE e.source_id = ? AND r.validity = 'current'
            """,
            (source_id,),
        ).fetchall()
        changed = 0
        for row in rows:
            if row["quote"] not in full_text:
                self.conn.execute(
                    "UPDATE revisions SET validity = 'unsupported_currently' WHERE id = ?",
                    (row["revision_id"],),
                )
                changed += 1
        return changed

    def latest_hash(self, source_id: int) -> str | None:
        row = self.conn.execute(
            "SELECT content_hash FROM source_versions WHERE source_id = ? ORDER BY id DESC LIMIT 1",
            (source_id,),
        ).fetchone()
        return row["content_hash"] if row else None

    def count(self, table: str) -> int:
        allowed = {
            "sources", "topics", "revisions", "events", "holds", "rejections",
            "revision_evidence", "runs",
        }
        if table not in allowed:
            raise ValueError(table)
        return int(self.conn.execute(f"SELECT COUNT(*) AS n FROM {table}").fetchone()["n"])

    def commit(self) -> None:
        self.conn.commit()
