"""Ingestion pipeline. Python validates and writes. The responder only returns JSON decisions."""

from __future__ import annotations

import os
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from narrative.discover import discover, transcript_count
from narrative.policy import assign_label, local_support, normalize, publication_ok
from narrative.render import render_views
from narrative.store import Store
from shared.hashing import sha256_file, sha256_text
from shared.privacy import SourceConfig, guard_before_model


class LockBusy(Exception):
    pass


class RunLock:
    def __init__(self, path: Path):
        self.path = path
        self._fd: int | None = None

    def __enter__(self) -> "RunLock":
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise LockBusy() from exc
        os.write(self._fd, str(os.getpid()).encode())
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._fd is not None:
            os.close(self._fd)
            self.path.unlink(missing_ok=True)
            self._fd = None


def chunk_text(text: str, size: int = 8000) -> list[dict]:
    lines = text.splitlines() or [""]
    if len(text) <= size:
        return [{"text": text, "start_line": 1, "end_line": len(lines)}]
    chunks: list[dict] = []
    buf: list[str] = []
    start = 1
    for index, line in enumerate(lines, start=1):
        buf.append(line)
        if sum(len(item) + 1 for item in buf) >= size and len(buf) > 8:
            chunks.append({"text": "\n".join(buf), "start_line": start, "end_line": index})
            buf = buf[-8:]
            start = index - len(buf) + 1
    if buf:
        chunks.append({"text": "\n".join(buf), "start_line": start, "end_line": len(lines)})
    return chunks


def prompt_hash(vault: Path) -> str:
    extract = (vault / "prompts" / "extract_v1.md").read_text(encoding="utf-8")
    match = (vault / "prompts" / "match_v1.md").read_text(encoding="utf-8")
    return sha256_text(extract + "\n" + match)


def page_body(claim: dict) -> str:
    text = claim["text"].strip()
    method = (claim.get("method") or text).strip()
    angle = (claim.get("angle") or text).strip()
    return f"## Idea\n{text} [S1]\n\n## Method investigated\n{method} [S1]\n\n## Publication angle\n{angle} [S1]\n"


@dataclass
class Job:
    command: str
    config: SourceConfig
    db_path: Path
    responder: object
    views_dir: Path
    vault: Path
    dry_run: bool = False
    batch_size: int = 25
    only_path: Path | None = None
    manual_claim: dict | None = None
    live: bool = False
    manifest_path: Path | None = None
    audit_path: Path | None = None
    extra: dict = field(default_factory=dict)


def adapter_proven(vault: Path) -> bool:
    path = vault / "development" / "adapter_proof.json"
    if not path.is_file():
        return False
    import json

    data = json.loads(path.read_text(encoding="utf-8"))
    flags_closed = data.get("shell") is False and data.get("force") is False and data.get("yolo") is False
    if bool(data.get("proven")) and flags_closed:
        return True
    cli = data.get("cli") if isinstance(data.get("cli"), dict) else {}
    return (
        flags_closed
        and data.get("backfill_unlocked") is True
        and cli.get("mode") == "ask"
        and cli.get("force") is False
        and cli.get("yolo") is False
    )


def execute(job: Job) -> dict:
    files = discover(job.config)
    if job.dry_run:
        return {
            "status": "dry_run",
            "files": [str(item.path) for item in files],
            "writes": 0,
            "model_calls": 0,
            "conversation_sources": "available" if transcript_count(files) else "unavailable",
        }
    if job.live and not adapter_proven(job.vault):
        _write_blocked_audit(job)
        return {
            "status": "blocked_privacy_or_secret",
            "reason": "adapter_not_proven",
            "topics": 0,
            "writes": 0,
        }
    job.db_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with RunLock(job.db_path.parent / "narrative.lock"):
            return _execute_locked(job, files)
    except LockBusy:
        return {"status": "failed_or_partial", "reason": "overlap_lock", "writes": 0}


def _execute_locked(job: Job, files) -> dict:
    store = Store(job.db_path)
    run_id = str(uuid.uuid4())
    phash = prompt_hash(job.vault)
    store.start_run(run_id, job.command, phash)
    wrote = False
    failed = False
    try:
        if job.command == "refresh":
            if _apply_renames_and_deletions(store, job, files):
                wrote = True
        if job.only_path is not None:
            reason = guard_before_model(job.only_path, job.config)
            if reason != "eligible":
                store.reject(run_id, str(job.only_path), reason)
                failed = False
        pending = _pending(store, job, files)
        for item in pending[: job.batch_size]:
            outcome = _process_file(store, job, item, run_id, phash)
            if outcome == "failed":
                failed = True
            elif outcome == "wrote":
                wrote = True
        if failed:
            status = "failed_or_partial"
            store.finish_run(run_id, status, None, publish=False)
        else:
            status = "success_with_changes" if wrote else "success_no_changes"
            manifest = _manifest(store, run_id, status, phash, files)
            store.finish_run(run_id, status, manifest, publish=True)
            render_views(store, job.views_dir)
            if job.manifest_path:
                job.manifest_path.parent.mkdir(parents=True, exist_ok=True)
                job.manifest_path.write_text(
                    __import__("json").dumps(manifest, indent=2), encoding="utf-8"
                )
        store.commit()
        return {
            "status": status,
            "run_id": run_id,
            "topics": store.count("topics"),
            "revisions": store.count("revisions"),
            "events": store.count("events"),
            "writes": store.count("revisions"),
            "holds": store.count("holds"),
            "rejections": store.count("rejections"),
            "conversation_sources": manifest.get("conversation_sources") if not failed else "unavailable",
        }
    finally:
        store.close()


def _pending(store: Store, job: Job, files) -> list:
    chosen = files
    if job.only_path is not None:
        target = job.only_path.resolve()
        chosen = [item for item in files if item.path.resolve() == target]
        if not chosen:
            from narrative.discover import FoundFile

            chosen = [FoundFile(target, target.parent.name, "add")]
    pending = []
    for item in chosen:
        reason = guard_before_model(item.path, job.config)
        if reason != "eligible":
            continue
        digest = sha256_file(item.path)
        row = store.conn.execute(
            "SELECT id FROM sources WHERE canonical_path = ?", (str(item.path),)
        ).fetchone()
        if row:
            state = store.state_for(int(row["id"]))
            if state and state["outcome"] != "failed" and state["last_hash"] == digest:
                continue
        pending.append(item)
    return pending


def _process_file(store: Store, job: Job, item, run_id: str, phash: str) -> str:
    reason = guard_before_model(item.path, job.config)
    if reason != "eligible":
        return "skipped"
    text = item.path.read_text(encoding="utf-8")
    digest = sha256_file(item.path)
    privacy = assign_label(None)
    source_id = store.upsert_source(item.project, str(item.path), privacy)
    version_id = store.add_version(source_id, digest, "file")
    if store.flag_missing_quotes(source_id, text):
        store.set_state(source_id, digest, run_id, "processed", "quotes_flagged")
        store.commit()
        return "wrote"
    claims = _claims_for(job, item.path, text)
    if claims is None:
        store.set_state(source_id, digest, run_id, "failed", "invalid_json")
        store.reject(run_id, str(item.path), "invalid_json")
        store.commit()
        return "failed"
    wrote = False
    held = False
    for claim in claims:
        result = _apply_claim(store, job, claim, text, item, source_id, version_id, run_id, phash)
        if result == "wrote":
            wrote = True
        elif result == "held":
            held = True
    outcome = "held" if held and not wrote else "processed"
    store.set_state(source_id, digest, run_id, outcome, "")
    store.commit()
    return "wrote" if wrote else "noop"


def _claims_for(job: Job, path: Path, text: str) -> list[dict] | None:
    if job.manual_claim is not None and job.only_path is not None and path.resolve() == job.only_path.resolve():
        return [dict(job.manual_claim)]
    collected: list[dict] = []
    for index, chunk in enumerate(chunk_text(text)):
        for _attempt in range(2):
            try:
                payload = job.responder.extract(path=str(path), chunk=chunk["text"], chunk_index=index)
            except (TypeError, ValueError):
                continue
            if not isinstance(payload, dict) or not isinstance(payload.get("claims"), list):
                continue
            for claim in payload["claims"]:
                if isinstance(claim, dict):
                    collected.append(claim)
            break
        else:
            return None
    return collected


def _apply_claim(store, job, claim, text, item, source_id, version_id, run_id, phash) -> str:
    claim.pop("tool", None)
    claim.pop("read_path", None)
    supported, reason = local_support(claim, text)
    if supported and hasattr(job.responder, "support"):
        extra = job.responder.support(claim=claim, passage=claim.get("quote") or "")
        if not isinstance(extra, dict) or not extra.get("supported"):
            supported = False
            reason = (extra or {}).get("reason") or "model_support_failed" if isinstance(extra, dict) else "model_support_failed"
    if not supported:
        store.reject(run_id, str(item.path), reason)
        return "rejected"
    if not publication_ok(claim):
        store.reject(run_id, str(item.path), "no_publication_value")
        return "rejected"
    label = assign_label(claim.get("privacy"))
    store.conn.execute(
        "UPDATE sources SET privacy_label = ? WHERE id = ? AND privacy_label != 'restricted'",
        (label, source_id),
    )
    quote = claim["quote"]
    existing = store.quote_topic(quote) or store.claim_topic(normalize(claim["text"]))
    if existing:
        store.link_existing_quote(quote, source_id, version_id)
        return "noop"
    candidates = store.candidates(claim.get("title") or claim["text"])
    try:
        decision = job.responder.match(claim=claim, candidates=candidates)
    except (TypeError, ValueError):
        store.hold(run_id, str(item.path), "invalid_match_json")
        return "held"
    if not isinstance(decision, dict):
        store.hold(run_id, str(item.path), "invalid_match_json")
        return "held"
    kind = decision.get("decision")
    if kind in (None, "UNCERTAIN"):
        store.hold(run_id, str(item.path), decision.get("reason") or "uncertain_match")
        return "held"
    if kind == "NO_OP":
        return "noop"
    if kind == "APPEND_REVISION":
        topic_id = decision.get("topic_id")
        allowed = {item["id"] for item in candidates}
        if topic_id not in allowed or not store.topic_exists(int(topic_id)):
            store.hold(run_id, str(item.path), "append_target_not_in_candidates")
            return "held"
        topic_id = int(topic_id)
    elif kind == "CREATE_TOPIC":
        topic_id = store.create_topic(claim.get("title") or claim["text"][:80], claim["text"])
    else:
        store.hold(run_id, str(item.path), "unknown_decision")
        return "held"
    event_id = store.get_or_create_event(
        claim.get("event_key") or "",
        claim["text"],
        claim["status"],
        source_id,
    )
    revision_id, _number = store.add_revision(topic_id, claim["status"], page_body(claim), phash)
    store.add_evidence(
        revision_id,
        topic_id,
        event_id,
        source_id,
        version_id,
        quote,
        normalize(claim["text"]),
        label,
    )
    return "wrote"


def _apply_renames_and_deletions(store: Store, job: Job, files) -> bool:
    discovered = {str(item.path): item for item in files}
    hashes = {str(item.path): sha256_file(item.path) for item in files}
    changed = False
    for source in store.active_sources():
        path = source["canonical_path"]
        if path in discovered:
            continue
        previous = store.latest_hash(int(source["id"]))
        match_path = next((candidate for candidate, digest in hashes.items() if digest == previous), None)
        if match_path and store.conn.execute(
            "SELECT 1 FROM sources WHERE canonical_path = ?", (match_path,)
        ).fetchone() is None:
            store.rename_source(int(source["id"]), match_path)
            changed = True
            continue
        store.mark_removed(int(source["id"]))
        changed = True
    store.commit()
    return changed


def _manifest(store: Store, run_id: str, status: str, phash: str, files) -> dict:
    topics = store.conn.execute("SELECT id FROM topics").fetchall()
    revisions = store.conn.execute(
        "SELECT id, topic_id, validity, status FROM revisions"
    ).fetchall()
    return {
        "run_id": run_id,
        "status": status,
        "prompt_hash": phash,
        "files_discovered": len(files),
        "conversation_sources": "available" if transcript_count(files) else "unavailable",
        "topic_ids": [row["id"] for row in topics],
        "revision_ids": [row["id"] for row in revisions if row["validity"] == "current"],
        "withheld_revision_ids": [row["id"] for row in revisions if row["validity"] != "current"],
        "published": False,
    }


def _write_blocked_audit(job: Job) -> None:
    if job.audit_path is None:
        return
    job.audit_path.parent.mkdir(parents=True, exist_ok=True)
    job.audit_path.write_text(
        "\n".join(
            [
                "# Narrative backfill audit",
                "",
                "Real ingestion did not run. The headless Cursor adapter is not proven.",
                "No PKB file was sent to a model. Fixture tests are not PKB history.",
                "",
                "- discovered: 0",
                "- eligible: 0",
                "- read: 0",
                "- topics: 0",
                "- revisions: 0",
                "- reason: adapter_not_proven",
                "",
            ]
        ),
        encoding="utf-8",
    )
