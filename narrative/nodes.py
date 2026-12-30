"""N1-N9 node implementations. Each node returns only its owned delta."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from narrative.config import ProjectConfig
from narrative.links import parse_links
from narrative.policy import (
    attribution_ok,
    conservative_privacy,
    evidence_type_ok,
    origin_ok,
    privacy_ok,
    quote_in_text,
    status_ok,
)
from narrative.render import content_hash, render_index, render_topic
from narrative.schemas import CHANGE_TYPES, parse_node
from narrative.storage import ProjectStore, empty_project_context, read_jsonl, write_json


def read_jsonl_safe(path):
    return read_jsonl(path)
from shared.hashing import sha256_file, sha256_text
from shared.json_schema import validate_instance
from shared.privacy import within_root

PROMPT_FILES = {
    "shared": "shared_context_v2.md",
    "shared_addendum": "shared_context_v2_2_addendum.md",
    "N2": "reference_triage_v2.md",
    "N4": "n4_prompt_v2_2.md",
    "N5": "n5_prompt_v2_2.md",
    "N5b": "n5b_prompt_v2_2.md",
    "N6": "curate_topics_v2.md",
    "N6_addendum": "n6_input_v2_2_addendum.md",
    "N7": "synthesize_narrative_v2.md",
    "N7_addendum": "n7_input_v2_2_addendum.md",
    "N7R": "revise_narrative_v2.md",
    "N8": "validate_narrative_v2.md",
    "N8_addendum": "n8_validation_v2_2_addendum.md",
}

DETAIL_KEYS = (
    "question_or_objective",
    "motivation_and_constraints",
    "mechanism_or_method",
    "inputs_and_outputs",
    "assumptions_and_parameters",
    "decisions_and_alternatives",
    "implementation_artifacts",
    "observations_and_results",
    "limitations_and_unknowns",
    "other_grounded_details",
)

DETAIL_KEY_ALIASES = {
    "question_and_motivation": "motivation_and_constraints",
    "constraints": "motivation_and_constraints",
    "limitations": "limitations_and_unknowns",
    "context_and_provenance": "other_grounded_details",
    "question": "question_or_objective",
    "motivation": "motivation_and_constraints",
}

N5B_OPERATION_KEYS = {
    "operation",
    "target_item_id",
    "provisional_item_key",
    "facet",
    "subject_key",
    "statement",
    "detail_patch",
    "evidence_ids",
    "history_change_ids",
    "related_item_ids",
    "reason",
    "relationship_type",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def prompt_text(vault: Path, name: str) -> str:
    return (vault / "prompts" / name).read_text(encoding="utf-8")


def prompt_hashes(vault: Path) -> dict[str, str]:
    hashes = {}
    for key, name in PROMPT_FILES.items():
        path = vault / "prompts" / name
        hashes[key] = "sha256:" + sha256_file(path) if path.is_file() else ""
    return hashes


def _excluded(path: Path, config: ProjectConfig) -> bool:
    resolved = path.resolve()
    relative = None
    for root in config.allowed_roots():
        try:
            relative = resolved.relative_to(root.resolve())
            break
        except ValueError:
            continue
    check = relative if relative is not None else Path(resolved.name)
    parts = {part.lower() for part in check.parts}
    if parts & {name.lower() for name in config.exclude_dir_names}:
        return True
    text = str(check).replace("/", "\\").lower()
    for needle in config.exclude_substrings:
        if needle.replace("/", "\\").lower() in text:
            return True
    return False


def _eligible_file(path: Path, config: ProjectConfig) -> str:
    if path.is_symlink():
        return "symlink_rejected"
    if any(part == ".." for part in path.parts):
        return "traversal_rejected"
    resolved = path.resolve()
    if not any(within_root(resolved, root) for root in config.allowed_roots()):
        return "outside_allowlist"
    if _excluded(resolved, config):
        return "excluded_path"
    if resolved.suffix.lower() in {item.lower() for item in config.unsupported_suffixes}:
        return "unsupported_format"
    if resolved.suffix.lower() not in {".md", ".txt", ".py", ".json"}:
        return "unsupported_format"
    try:
        size = resolved.stat().st_size
    except OSError:
        return "unreadable"
    if size > config.max_bytes:
        return "skipped_too_large"
    return "eligible"


def discover_entries(config: ProjectConfig) -> list[Path]:
    found: list[Path] = []
    seen: set[Path] = set()

    def add(path: Path) -> None:
        if not path.is_file():
            return
        resolved = path.resolve()
        if resolved in seen:
            return
        if _eligible_file(resolved, config) not in {"eligible", "unsupported_format"}:
            if _eligible_file(resolved, config) != "unsupported_format":
                return
        seen.add(resolved)
        found.append(resolved)

    for name in config.entry_files:
        add(config.tier2_root / name)
    for pattern in config.include_globs:
        for path in config.tier2_root.glob(pattern):
            add(path)
    if config.pdj_chapter and config.pdj_chapter.is_dir():
        for path in sorted(config.pdj_chapter.glob("*.md")):
            add(path)
    for suffix in config.unsupported_suffixes:
        for path in config.tier2_root.glob(f"*{suffix}"):
            add(path)
    found.sort(key=lambda item: str(item).lower())
    return found


def n1_select(config: ProjectConfig, store: ProjectStore, mode: str) -> dict:
    store.init()
    store.recover()
    state = store.state()
    previous = state.get("source_index") or {}
    entries = []
    changed = []
    holds = []
    for path in discover_entries(config):
        rel = _rel(path, config)
        eligibility = _eligible_file(path, config)
        if eligibility == "unsupported_format":
            holds.append({"path": rel, "reason": "unsupported_format"})
            entries.append(
                {
                    "path": rel,
                    "status": "inaccessible",
                    "reason": "unsupported_format",
                    "current_hash": None,
                    "previous_hash": previous.get(rel),
                }
            )
            continue
        if eligibility != "eligible":
            holds.append({"path": rel, "reason": eligibility})
            continue
        digest = "sha256:" + sha256_file(path)
        prior = previous.get(rel)
        if prior is None:
            status = "new"
        elif prior != digest:
            status = "bytes_changed"
        else:
            status = "unchanged"
        row = {
            "path": rel,
            "abs_path": str(path),
            "status": status,
            "current_hash": digest,
            "previous_hash": prior,
        }
        entries.append(row)
        if status != "unchanged":
            changed.append(row)
    last_ok = state.get("last_successful_run_id")
    signatures = state.get("processing_signatures") or {}
    contract = contract_signature(config.vault)
    pending = []
    for row in entries:
        digest = row.get("current_hash")
        if not digest:
            continue
        expected = processing_signature(digest, config.vault)
        if signatures.get(row["path"]) != expected or row["status"] != "unchanged":
            pending.append(row)
    no_change = bool(last_ok) and not pending and mode != "initial_backfill"
    if mode == "initial_backfill" and not last_ok:
        pending = [row for row in entries if row.get("current_hash")]
        no_change = False
    changed = pending
    _ = contract
    return {
        "run_scope": {
            "project_id": config.project_id,
            "mode": mode,
            "allowed_roots": [str(path) for path in config.allowed_roots()],
        },
        "changed_entries": changed,
        "entry_manifest": entries,
        "holds": holds,
        "no_change": no_change,
        "source_change_reasons": [row["status"] for row in changed],
    }


def _rel(path: Path, config: ProjectConfig) -> str:
    try:
        return path.resolve().relative_to(config.pkb_root.resolve()).as_posix()
    except ValueError:
        return path.name


def n2_discover_and_triage(config: ProjectConfig, n1: dict, responder) -> dict:
    discovered = []
    decisions = []
    unresolved = []
    count = 0
    for entry in n1["changed_entries"]:
        path = Path(entry["abs_path"])
        text = path.read_text(encoding="utf-8")
        for link in parse_links(text):
            count += 1
            ref_id = f"ref_{count:03d}"
            item = {
                "reference_id": ref_id,
                "from_path": entry["path"],
                "raw_link_text": link.raw,
                "link_type": link.link_type,
                "target": link.target,
            }
            discovered.append(item)
            decision, reason, relevance, needed, hold = _deterministic_triage(config, path, link)
            decisions.append(
                {
                    "reference_id": ref_id,
                    "decision": decision,
                    "reason": reason,
                    "relevance": relevance,
                    "needed_context": needed,
                    "target": link.target,
                    "link_type": link.link_type,
                    "from_path": entry["path"],
                }
            )
            if hold:
                unresolved.append(hold)
            if count >= config.max_references_per_run:
                break
        if count >= config.max_references_per_run:
            break
    if responder is not None and discovered:
        envelope = {"node_id": "N2", "references": discovered, "project_id": config.project_id}
        try:
            raw = responder.complete_json("N2", _node_prompt(config.vault, "N2"), envelope)
            parsed = parse_node("N2", raw)
            by_id = {item.reference_id: item for item in parsed.references}
            for decision in decisions:
                model = by_id.get(decision["reference_id"])
                if model and decision["decision"] != "SKIP":
                    # FOLLOW remains a recommendation; Python still enforces allowlist in N3.
                    if model.decision == "HOLD":
                        decision["decision"] = "HOLD"
                        decision["reason"] = model.reason
        except Exception:
            pass
    return {"discovered": discovered, "decisions": decisions, "unresolved": unresolved}


def _deterministic_triage(config: ProjectConfig, source: Path, link) -> tuple[str, str, str, str, dict | None]:
    if link.link_type == "url":
        if config.external_sources == "review":
            hold = {
                "reference_id": "",
                "question": "External URL requires review before fetch.",
                "required_action": "Review configured scope/permissions or inspect locator; do not fetch now.",
            }
            return "HOLD", "external_review", "external reference", "", hold
        return "SKIP", "external_disallowed", "external", "", None
    resolved = _resolve_link(config, source, link.target, link.link_type)
    if resolved is None:
        hold = {
            "reference_id": "",
            "question": "Locator could not be resolved uniquely.",
            "required_action": "Review configured scope/permissions or inspect locator; do not fetch now.",
        }
        return "HOLD", "unresolved_locator", "possible project source", "", hold
    if not any(within_root(resolved, root) for root in config.allowed_roots()):
        hold = {
            "reference_id": "",
            "question": "Link leaves the selected project scope.",
            "required_action": "Review configured scope/permissions or inspect locator; do not fetch now.",
        }
        return "HOLD", "outside_scope", "cross-vault or unauthorized", "", hold
    if _excluded(resolved, config):
        return "SKIP", "excluded_path", "excluded by policy", "", None
    return "FOLLOW", "in_scope_local", "may support project understanding", "read the referenced local file", None


def _resolve_link(config: ProjectConfig, source: Path, target: str, link_type: str) -> Path | None:
    if link_type == "wikilink":
        name = target if target.endswith(".md") else target + ".md"
        candidates = []
        for root in config.allowed_roots():
            direct = root / name
            if direct.is_file():
                candidates.append(direct.resolve())
            for path in root.rglob(Path(name).name):
                if path.is_file():
                    candidates.append(path.resolve())
        uniq = []
        for item in candidates:
            if item not in uniq:
                uniq.append(item)
        if len(uniq) == 1:
            return uniq[0]
        return None
    candidate = (source.parent / target).resolve()
    if candidate.is_file():
        return candidate
    alt = (config.tier2_root / target).resolve()
    if alt.is_file():
        return alt
    return None


def n3_gather_one(config: ProjectConfig, store: ProjectStore, entry: dict, n2: dict | None = None) -> dict:
    fake_n1 = {"changed_entries": [entry], "entry_manifest": [entry], "holds": []}
    # One queued file per N3 call. FOLLOW targets are enqueued separately.
    return n3_gather(config, store, fake_n1, {"decisions": []})


def n3_gather(config: ProjectConfig, store: ProjectStore, n1: dict, n2: dict) -> dict:
    records = []
    passages = []
    failures = []
    to_fetch: list[Path] = []
    for entry in n1["changed_entries"]:
        if entry.get("abs_path"):
            to_fetch.append(Path(entry["abs_path"]))
    for decision in n2["decisions"]:
        if decision["decision"] != "FOLLOW":
            continue
        source = Path(n1_path(config, decision["from_path"]))
        resolved = _resolve_link(config, source, decision["target"], decision["link_type"])
        if resolved is None:
            failures.append({"reference_id": decision["reference_id"], "reason": "unresolved_after_follow"})
            continue
        eligibility = _eligible_file(resolved, config)
        if eligibility != "eligible":
            failures.append({"reference_id": decision["reference_id"], "reason": eligibility})
            continue
        to_fetch.append(resolved)
    sources_doc = store.sources()
    existing = {item["resolved_uri"]: item for item in sources_doc.get("sources", [])}
    state = store.state()
    next_source = int(state.get("next_source_n") or 1)
    seen: set[Path] = set()
    observed = utc_now()
    for path in to_fetch:
        resolved = path.resolve()
        if resolved in seen:
            continue
        seen.add(resolved)
        eligibility = _eligible_file(resolved, config)
        rel = _rel(resolved, config)
        if eligibility != "eligible":
            failures.append({"path": rel, "reason": eligibility})
            continue
        text = resolved.read_text(encoding="utf-8")
        digest = "sha256:" + sha256_text(text)
        current = existing.get(rel)
        if current is None:
            source_id = f"src_{next_source:03d}"
            next_source += 1
            current = {
                "source_id": source_id,
                "resolved_uri": rel,
                "prior_uris": [],
                "versions": [],
                "privacy": "internal",
                "origin": "local_project_record",
            }
            existing[rel] = current
        version_id = None
        for version in current["versions"]:
            if version["content_sha256"] == digest:
                version_id = version["source_version_id"]
                break
        if version_id is None:
            version_id = f"ver_{current['source_id']}_{len(current['versions']) + 1:03d}"
            current["versions"].append(
                {
                    "source_version_id": version_id,
                    "content_sha256": digest,
                    "observed_at": observed,
                    "read_status": "fetched",
                }
            )
            store.write_snapshot(version_id, text)
        source_passages = _passages(text, current["source_id"], version_id)
        records.append(
            {
                "source_id": current["source_id"],
                "source_version_id": version_id,
                "project_id": config.project_id,
                "resolved_uri": rel,
                "source_type": "pdj_or_project_document",
                "origin": current["origin"],
                "content_sha256": digest,
                "observed_at": observed,
                "privacy": current["privacy"],
                "access_scope": "approved_project_scope",
                "read_status": "fetched",
                "available_passages": source_passages,
                "text": text,
            }
        )
        passages.extend(source_passages)
    state["next_source_n"] = next_source
    store.save_state(state)
    store.save_sources({"sources": list(existing.values())})
    essential_fail = [item for item in failures if item.get("reason") in {"unreadable", "outside_allowlist"}]
    return {
        "records": records,
        "passages": passages,
        "failures": failures,
        "essential_failure": bool(essential_fail) and not records,
    }


def n1_path(config: ProjectConfig, rel: str) -> Path:
    return (config.pkb_root / rel).resolve()


def _passages(text: str, source_id: str, version_id: str) -> list[dict]:
    lines = text.splitlines()
    passages = []
    heading = "document"
    start = 1
    buf: list[str] = []
    index = 1

    def flush(end_line: int) -> None:
        nonlocal index, buf, start
        body = "\n".join(buf).strip()
        if not body:
            buf = []
            return
        passages.append(
            {
                "passage_id": f"{version_id}_p{index:03d}",
                "source_id": source_id,
                "source_version_id": version_id,
                "locator": f"heading: {heading}; lines: {start}-{end_line}",
                "quote_text": body,
                "section_context": heading,
            }
        )
        index += 1
        buf = []

    for line_no, line in enumerate(lines, start=1):
        if line.startswith("#"):
            flush(line_no - 1)
            heading = line.lstrip("#").strip() or heading
            start = line_no
            buf = [line]
            continue
        if not buf:
            start = line_no
        buf.append(line)
        if sum(len(item) + 1 for item in buf) >= 1800:
            flush(line_no)
            start = line_no + 1
    flush(len(lines) or 1)
    if not passages and text.strip():
        passages.append(
            {
                "passage_id": f"{version_id}_p001",
                "source_id": source_id,
                "source_version_id": version_id,
                "locator": "heading: document; lines: 1-1",
                "quote_text": text.strip(),
                "section_context": "document",
            }
        )
    return passages


def _node_prompt(vault: Path, node_id: str) -> str:
    shared = prompt_text(vault, PROMPT_FILES["shared"])
    addendum = prompt_text(vault, PROMPT_FILES["shared_addendum"])
    node = prompt_text(vault, PROMPT_FILES[node_id])
    extra = ""
    extra_key = f"{node_id}_addendum"
    if extra_key in PROMPT_FILES:
        extra = "\n\n" + prompt_text(vault, PROMPT_FILES[extra_key])
    return shared + "\n\n" + addendum + "\n\n" + node + extra + "\n\nReturn only one JSON object.\n"


def contract_signature(vault: Path) -> str:
    hashes = prompt_hashes(vault)
    schema_dir = vault / "schemas"
    for name in sorted(path.name for path in schema_dir.glob("*.schema.json")) if schema_dir.is_dir() else []:
        hashes[name] = "sha256:" + sha256_file(schema_dir / name)
    return sha256_text(json.dumps(hashes, sort_keys=True))


def processing_signature(content_hash: str, vault: Path) -> str:
    return sha256_text(content_hash + "|" + contract_signature(vault))


def n4_extract(config: ProjectConfig, store: ProjectStore, n3: dict, responder) -> dict:
    if responder is None:
        raise RuntimeError("responder_required")
    if len(n3.get("records") or []) != 1:
        raise ValueError("n4_requires_one_source")
    record = n3["records"][0]
    prompt = _node_prompt(config.vault, "N4")
    source_envelope = {
        "node_id": "N4",
        "project_id": config.project_id,
        "target_source_version_id": record["source_version_id"],
        "target_passage_ids": [item["passage_id"] for item in record["available_passages"]],
        "source_manifest": [
            {k: v for k, v in record.items() if k != "text"} | {"available_passages": record["available_passages"]}
        ],
    }
    raw = responder.complete_json("N4", prompt, source_envelope)
    validate_instance("n4_evidence_response_v2_2", raw, config.vault)
    by_passage = {item["passage_id"]: item for item in n3["passages"]}
    accepted = []
    rejected = []
    state = store.state()
    next_ev = int(state.get("next_evidence_n") or 1)
    existing = {(item["quote"], item["source_version_id"], item["text"]): item for item in store.evidence()}
    for claim in raw.get("claims") or []:
        passage = by_passage.get(claim.get("passage_id"))
        reason = None
        if passage is None:
            reason = "unknown_source_or_passage"
        elif claim.get("source_id") != record["source_id"]:
            reason = "source_id_mismatch"
        elif claim.get("source_version_id") != record["source_version_id"]:
            reason = "source_version_mismatch"
        elif not quote_in_text(claim.get("quote") or "", record["text"]):
            reason = "quote_not_in_source"
        elif not status_ok(claim.get("status") or ""):
            reason = "bad_status"
        elif not privacy_ok(claim.get("privacy") or ""):
            reason = "bad_privacy"
        elif not origin_ok(claim.get("origin") or ""):
            reason = "bad_origin"
        elif not attribution_ok(claim.get("attribution") or ""):
            reason = "bad_attribution"
        elif not evidence_type_ok(claim.get("evidence_type") or ""):
            reason = "bad_evidence_type"
        if reason:
            rejected.append({"event_key": claim.get("event_key"), "reason": reason})
            continue
        key = (claim["quote"], claim["source_version_id"], claim["text"])
        if key in existing:
            accepted.append(existing[key])
            continue
        evidence_id = f"ev_{next_ev:03d}"
        next_ev += 1
        event = dict(claim)
        event.update(
            {
                "evidence_id": evidence_id,
                "quote_locator": claim.get("source_locator"),
                "quote_sha256": "sha256:" + sha256_text(claim["quote"]),
                "resolved_uri": record["resolved_uri"],
            }
        )
        accepted.append(event)
        existing[key] = event
    store.stage_evidence(accepted)
    coverage = raw.get("coverage") or {}
    if coverage.get("target_source_version_id") != record["source_version_id"]:
        raise ValueError("n4_coverage_version_mismatch")
    state["next_evidence_n"] = next_ev
    store.save_state(state)
    return {
        "events": accepted,
        "rejected_candidates": rejected,
        "unresolved_questions": raw.get("unresolved_questions") or [],
        "extraction_notes": raw.get("extraction_notes") or "",
        "coverage": coverage,
        "new_events": [item for item in accepted if item["evidence_id"] not in {e["evidence_id"] for e in store.evidence()}],
        "source_version_id": record["source_version_id"],
    }


def n5_compare(config: ProjectConfig, store: ProjectStore, n3: dict, n4: dict, responder, working_context: dict) -> dict:
    record = n3["records"][0]
    prior = store.evidence()
    previous_version = None
    versions = []
    for source in store.sources().get("sources") or []:
        if source["source_id"] == record["source_id"]:
            versions = source.get("versions") or []
    if len(versions) >= 2:
        previous_version = versions[-2]["source_version_id"]
    envelope = {
        "node_id": "N5",
        "target_source_id": record["source_id"],
        "target_source_version_id": record["source_version_id"],
        "new_events": n4["events"],
        "prior_events": prior,
        "previous_same_source_version_id": previous_version,
        "project_context_overview": (working_context or {}).get("overview") or {},
        "knowledge_item_index": [
            {"item_id": item["item_id"], "subject_key": item["subject_key"], "facet": item["facet"]}
            for item in (working_context or {}).get("knowledge_items") or []
        ],
    }
    raw = responder.complete_json("N5", _node_prompt(config.vault, "N5"), envelope)
    raw = normalize_n5_response(raw)
    try:
        validate_instance("n5_document_report_response_v2_2", raw, config.vault)
    except Exception:
        raw = responder.complete_json(
            "N5",
            _node_prompt(config.vault, "N5")
            + "\nPrevious output failed schema validation. Return one complete JSON object with every required document_report field.\n",
            envelope,
        )
        raw = normalize_n5_response(raw)
        validate_instance("n5_document_report_response_v2_2", raw, config.vault)
    known_evidence = {item["evidence_id"] for item in n4["events"]} | {item["evidence_id"] for item in prior}
    known_keys = {item["event_key"] for item in n4["events"]} | {item.get("event_key") for item in prior}
    state = store.state()
    next_hist = int(state.get("next_history_n") or 1)
    registered_changes = []
    for change in raw.get("changes") or []:
        if change.get("change_type") not in CHANGE_TYPES:
            raise ValueError("bad_change_type")
        if any(eid not in known_evidence for eid in change.get("evidence_ids") or []):
            raise ValueError("n5_unknown_evidence")
        history_id = f"H-{next_hist:03d}"
        next_hist += 1
        registered = dict(change)
        registered["history_change_id"] = history_id
        registered_changes.append(registered)
    for contradiction in raw.get("contradictions") or []:
        if any(eid not in known_evidence for eid in contradiction.get("evidence_ids") or []):
            raise ValueError("n5_unknown_evidence")
    report_body = raw["document_report"]
    for group in report_body.get("information_groups") or []:
        if any(eid not in known_evidence for eid in group.get("evidence_ids") or []):
            raise ValueError("n5_unknown_evidence")
    persisted = {
        "schema_version": "2.2-incremental",
        "identity": {
            "project_id": config.project_id,
            "source_id": record["source_id"],
            "source_version_id": record["source_version_id"],
            "content_sha256": record["content_sha256"],
            "source_uri": record["resolved_uri"],
            "source_modified_at": None,
            "processed_at": utc_now(),
            "prompt_versions": {
                "N4": prompt_hashes(config.vault).get("N4") or "",
                "N5": prompt_hashes(config.vault).get("N5") or "",
            },
        },
        "document_reading": {
            "scope_description": report_body["scope_description"],
            "relation_to_project": report_body["relation_to_project"],
            "supporting_evidence_ids": report_body["supporting_evidence_ids"],
            "information_groups": report_body["information_groups"],
        },
        "history_analysis": report_body["history_analysis"],
        "coverage": report_body["coverage"],
    }
    validate_instance("document_report_v2_2", persisted, config.vault)
    state["next_history_n"] = next_hist
    store.save_state(state)
    _ = known_keys
    return {
        "changes": registered_changes,
        "unchanged_event_keys": raw.get("unchanged_event_keys") or [],
        "contradictions": raw.get("contradictions") or [],
        "unresolved_questions": raw.get("unresolved_questions") or [],
        "document_report": persisted,
        "model_document_report": report_body,
    }


def _empty_details() -> dict:
    return {
        "question_or_objective": "",
        "motivation_and_constraints": [],
        "mechanism_or_method": "",
        "inputs_and_outputs": [],
        "assumptions_and_parameters": [],
        "decisions_and_alternatives": [],
        "implementation_artifacts": [],
        "observations_and_results": [],
        "limitations_and_unknowns": [],
        "other_grounded_details": [],
    }


def _apply_detail_patch(details: dict, patch: dict | None) -> dict:
    merged = dict(details or _empty_details())
    for key, value in (patch or {}).items():
        if key not in DETAIL_KEYS:
            raise ValueError("n5b_unknown_detail_key")
        if isinstance(value, list):
            current = list(merged.get(key) or [])
            for item in value:
                if item not in current:
                    current.append(item)
            merged[key] = current
        else:
            merged[key] = value
    for key in DETAIL_KEYS:
        merged.setdefault(key, [] if key != "question_or_objective" and key != "mechanism_or_method" else "")
    return merged


def _as_detail_values(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item) for item in value if str(item).strip()]
    text = str(value).strip()
    return [text] if text else []


def _question_text(item) -> str:
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        return str(item.get("question") or item.get("text") or json.dumps(item, ensure_ascii=False))
    return str(item)


def normalize_n5_response(payload: dict) -> dict:
    cleaned = dict(payload)
    report = dict(cleaned.get("document_report") or {})
    history = dict(report.get("history_analysis") or {})
    history["unresolved_questions"] = [_question_text(item) for item in history.get("unresolved_questions") or []]
    history.setdefault("change_keys", [item.get("change_key") for item in cleaned.get("changes") or [] if item.get("change_key")])
    history.setdefault("unchanged_event_keys", list(cleaned.get("unchanged_event_keys") or []))
    history.setdefault("contradiction_keys", [item.get("contradiction_key") for item in cleaned.get("contradictions") or [] if item.get("contradiction_key")])
    history.setdefault("previous_same_source_version_id", None)
    history.setdefault("source_version_delta_note", "")
    report["history_analysis"] = history
    report.setdefault("scope_description", "Source-version reading assembled from accepted evidence.")
    report.setdefault("relation_to_project", "Registered project source.")
    report.setdefault("supporting_evidence_ids", [])
    report.setdefault("information_groups", [])
    coverage = dict(report.get("coverage") or {})
    coverage["important_unknowns"] = [_question_text(item) for item in coverage.get("important_unknowns") or []]
    coverage["unread_or_held_references"] = [_question_text(item) for item in coverage.get("unread_or_held_references") or []]
    coverage.setdefault("n4_complete_for_supplied_passages", True)
    coverage.setdefault("ready_for_accumulation", True)
    report["coverage"] = coverage
    groups = []
    for group in report.get("information_groups") or []:
        item = dict(group)
        item["open_questions"] = [_question_text(entry) for entry in item.get("open_questions") or []]
        groups.append(item)
    report["information_groups"] = groups
    cleaned["document_report"] = report
    return cleaned


def normalize_n5b_patch(payload: dict) -> dict:
    cleaned = dict(payload)
    operations = []
    for operation in cleaned.get("operations") or []:
        item = {key: value for key, value in operation.items() if key in N5B_OPERATION_KEYS}
        patch = dict(item.get("detail_patch") or {})
        normalized = {}
        extras = []
        for key, value in patch.items():
            target = key if key in DETAIL_KEYS else DETAIL_KEY_ALIASES.get(key)
            if target is None:
                extras.extend(_as_detail_values(value))
                continue
            if target in {"question_or_objective", "mechanism_or_method"}:
                values = _as_detail_values(value)
                normalized[target] = values[0] if values else ""
            else:
                current = list(normalized.get(target) or [])
                for entry in _as_detail_values(value):
                    if entry not in current:
                        current.append(entry)
                normalized[target] = current
        if extras:
            current = list(normalized.get("other_grounded_details") or [])
            for entry in extras:
                if entry not in current:
                    current.append(entry)
            normalized["other_grounded_details"] = current
        if normalized:
            item["detail_patch"] = normalized
        elif "detail_patch" in item:
            item["detail_patch"] = {}
        operations.append(item)
    cleaned["operations"] = operations
    return cleaned


def n5b_accumulate(
    config: ProjectConfig,
    store: ProjectStore,
    n4: dict,
    n5: dict,
    responder,
    working_context: dict,
) -> dict:
    report = n5["document_report"]
    envelope = {
        "node_id": "N5b",
        "project_id": config.project_id,
        "target_source_id": report["identity"]["source_id"],
        "target_source_version_id": report["identity"]["source_version_id"],
        "document_report": report,
        "evidence": n4["events"],
        "changes": n5["changes"],
        "contradictions": n5["contradictions"],
        "working_context": working_context,
    }
    raw = responder.complete_json("N5b", _node_prompt(config.vault, "N5b"), envelope)
    raw = normalize_n5b_patch(raw)
    validate_instance("n5b_accumulation_patch_v2_2", raw, config.vault)
    if raw.get("source_version_id") != report["identity"]["source_version_id"]:
        raise ValueError("n5b_source_version_mismatch")
    return apply_n5b_patch(config, store, n4, n5, working_context, raw)


def apply_n5b_patch(config: ProjectConfig, store: ProjectStore, n4: dict, n5: dict, working_context: dict, patch: dict) -> dict:
    context = json.loads(json.dumps(working_context or empty_project_context(config.project_id)))
    items = {item["item_id"]: item for item in context.get("knowledge_items") or []}
    known_evidence = {item["evidence_id"] for item in store.evidence()} | {item["evidence_id"] for item in n4["events"]}
    history_ids = {item["history_change_id"] for item in n5.get("changes") or []} | set(context.get("history_change_ids") or [])
    group_keys = {group["group_key"] for group in n5["document_report"]["document_reading"].get("information_groups") or []}
    operations = patch.get("operations") or []
    if any(item.get("operation") == "NO_OP" for item in operations) and len(operations) != 1:
        raise ValueError("n5b_noop_must_be_alone")
    state = store.state()
    next_item = int(state.get("next_item_n") or 1)
    next_rel = int(state.get("next_relationship_n") or 1)
    provisional = {}
    evidence_by_id = {item["evidence_id"]: item for item in list(store.evidence()) + list(n4["events"])}
    for operation in operations:
        kind = operation.get("operation")
        for eid in operation.get("evidence_ids") or []:
            if eid not in known_evidence:
                raise ValueError("n5b_unknown_evidence")
        for hid in operation.get("history_change_ids") or []:
            if hid not in history_ids:
                raise ValueError("n5b_unknown_history")
        if kind == "NO_OP":
            continue
        if kind == "ADD_ITEM":
            item_id = f"KI-{next_item:03d}"
            next_item += 1
            provisional[operation.get("provisional_item_key")] = item_id
            stages = []
            for eid in operation.get("evidence_ids") or []:
                event = evidence_by_id[eid]
                stages.append({"evidence_id": eid, "status": event["status"], "scope": event.get("claim_scope") or ""})
            items[item_id] = {
                "item_id": item_id,
                "facet": operation.get("facet") or "supporting_record",
                "subject_key": operation.get("subject_key") or operation.get("statement") or item_id,
                "current_statement": operation.get("statement") or "",
                "current_evidence_ids": list(operation.get("evidence_ids") or []),
                "details": _apply_detail_patch(_empty_details(), operation.get("detail_patch")),
                "claim_stages": stages,
                "history_change_ids": list(operation.get("history_change_ids") or []),
                "source_version_ids": [n5["document_report"]["identity"]["source_version_id"]],
                "currentness": "current_supported",
                "related_item_ids": list(operation.get("related_item_ids") or []),
            }
            continue
        target = operation.get("target_item_id")
        if kind != "ADD_OPEN_QUESTION" and target not in items:
            raise ValueError("n5b_unknown_item")
        if kind == "EXTEND_ITEM":
            item = items[target]
            if operation.get("statement"):
                item["current_statement"] = operation["statement"]
            item["details"] = _apply_detail_patch(item.get("details") or _empty_details(), operation.get("detail_patch"))
            for eid in operation.get("evidence_ids") or []:
                if eid not in item["current_evidence_ids"]:
                    item["current_evidence_ids"].append(eid)
                event = evidence_by_id[eid]
                item["claim_stages"].append({"evidence_id": eid, "status": event["status"], "scope": event.get("claim_scope") or ""})
            version_id = n5["document_report"]["identity"]["source_version_id"]
            if version_id not in item["source_version_ids"]:
                item["source_version_ids"].append(version_id)
            continue
        if kind == "SUPERSEDE_ITEM":
            if not operation.get("history_change_ids"):
                raise ValueError("n5b_supersede_requires_history")
            items[target]["currentness"] = "historical_superseded"
            continue
        if kind == "MARK_CONTESTED":
            items[target]["currentness"] = "contested"
            continue
        if kind == "LINK_ITEMS":
            rel_type = operation.get("relationship_type")
            if not rel_type:
                raise ValueError("n5b_missing_relationship_type")
            related = operation.get("related_item_ids") or []
            if not related or any(item_id not in items and item_id not in provisional.values() for item_id in related):
                raise ValueError("n5b_unknown_item")
            for other in related:
                resolved = provisional.get(other, other)
                rel_id = f"KR-{next_rel:03d}"
                next_rel += 1
                context.setdefault("knowledge_relationships", []).append(
                    {
                        "relationship_id": rel_id,
                        "from_item_id": target,
                        "to_item_id": resolved,
                        "relationship_type": rel_type,
                        "evidence_ids": list(operation.get("evidence_ids") or []),
                        "history_change_ids": list(operation.get("history_change_ids") or []),
                    }
                )
                if resolved not in items[target]["related_item_ids"]:
                    items[target]["related_item_ids"].append(resolved)
            continue
        if kind == "ADD_OPEN_QUESTION":
            question = operation.get("statement") or ""
            if question and question not in context["open_questions"]:
                context["open_questions"].append(question)
            continue
        raise ValueError("n5b_unknown_operation")
    consumed = patch.get("consumed_document_group_keys") or []
    if any(key not in group_keys for key in consumed) and group_keys:
        raise ValueError("n5b_unknown_group")
    overview = patch.get("overview_patch") or {}
    if overview.get("replace_summary"):
        for eid in overview.get("supporting_evidence_ids") or []:
            if eid not in known_evidence:
                raise ValueError("n5b_unknown_evidence")
        context["overview"]["summary"] = overview["replace_summary"]
        context["overview"]["evidence_ids"] = list(overview.get("supporting_evidence_ids") or [])
    if patch.get("coverage_note"):
        context["overview"]["coverage_note"] = patch["coverage_note"]
    version_id = n5["document_report"]["identity"]["source_version_id"]
    if version_id not in context["processed_source_version_ids"]:
        context["processed_source_version_ids"].append(version_id)
    for change in n5.get("changes") or []:
        hid = change["history_change_id"]
        if hid not in context["history_change_ids"]:
            context["history_change_ids"].append(hid)
    context["knowledge_items"] = list(items.values())
    context["knowledge_relationships"] = context.get("knowledge_relationships") or []
    context["context_revision"] = int(context.get("context_revision") or 0) + 1
    context.setdefault("integration_history", []).append(f"{version_id}:{context['context_revision']}")
    validate_instance("project_context_v2_2", context, config.vault)
    state["next_item_n"] = next_item
    state["next_relationship_n"] = next_rel
    store.save_state(state)
    return {"patch": patch, "working_context": context}


def n6_curate(config: ProjectConfig, store: ProjectStore, n4: dict, n5: dict, responder, working_context: dict | None = None) -> dict:
    envelope = {
        "node_id": "N6",
        "evidence": n4["events"] or store.evidence(),
        "history": n5,
        "working_project_context": working_context or store.project_context(),
        "document_reports": [
            {
                "source_id": item.get("identity", {}).get("source_id"),
                "source_version_id": item.get("identity", {}).get("source_version_id"),
                "scope_description": (item.get("document_reading") or {}).get("scope_description"),
            }
            for item in store.list_reports()
        ],
        "existing_topics": [
            {
                "topic_id": item["topic_id"],
                "title": item["title"],
                "subject_focus": item.get("subject_focus"),
                "central_question": item.get("central_question"),
            }
            for item in store.topics()
        ],
    }
    raw = responder.complete_json("N6", _node_prompt(config.vault, "N6"), envelope)
    parsed = parse_node("N6", raw)
    known_topics = {item["topic_id"] for item in store.topics()}
    known_evidence = {item["evidence_id"] for item in (n4.get("events") or [])} | {item["evidence_id"] for item in store.evidence()}
    decisions = {item.proposal_key: item for item in parsed.topic_decisions}
    for proposal in parsed.topic_proposals:
        if proposal.proposal_key not in decisions:
            raise ValueError("n6_missing_decision")
        if any(eid not in known_evidence for eid in proposal.evidence_ids):
            raise ValueError("n6_unknown_evidence")
    for decision in parsed.topic_decisions:
        if decision.decision == "CREATE_TOPIC" and decision.topic_id is not None:
            raise ValueError("n6_create_must_not_assign_id")
        if decision.decision == "APPEND_REVISION":
            if decision.topic_id not in known_topics:
                raise ValueError("n6_append_unknown_topic")
        if decision.topic_id is not None and decision.topic_id not in known_topics:
            raise ValueError("n6_unknown_topic")
    selected = []
    pending = []
    for proposal in parsed.topic_proposals:
        decision = decisions[proposal.proposal_key]
        if decision.decision in {"CREATE_TOPIC", "APPEND_REVISION"}:
            selected.append({"proposal": proposal.model_dump(), "decision": decision.model_dump()})
        elif decision.decision == "UNCERTAIN":
            pending.append({"proposal": proposal.model_dump(), "decision": decision.model_dump()})
    return {
        **parsed.model_dump(),
        "selected": selected,
        "pending": pending,
    }


def n7_synthesize(config: ProjectConfig, store: ProjectStore, n4: dict, n5: dict, n6: dict, responder, repair=None) -> dict:
    if not n6["selected"]:
        return {"narratives": [], "updated_project_summary": "", "unresolved_questions": []}
    node_id = "N7R" if repair else "N7"
    envelope = {
        "node_id": node_id,
        "selected": n6["selected"],
        "evidence": n4["events"] or store.evidence(),
        "history": n5,
        "working_project_context": store.load_working_context(n6.get("run_id") or "") if n6.get("run_id") else store.project_context(),
        "prior_topics": store.topics(),
        "repair": repair,
    }
    raw = responder.complete_json(node_id, _node_prompt(config.vault, node_id), envelope)
    parsed = parse_node("N7R" if repair else "N7", raw)
    selected_keys = {item["proposal"]["proposal_key"] for item in n6["selected"]}
    known_evidence = {item["evidence_id"] for item in (n4.get("events") or [])} | {item["evidence_id"] for item in store.evidence()}
    for narrative in parsed.narratives:
        if narrative.proposal_key not in selected_keys:
            raise ValueError("n7_unknown_proposal")
        joined = " ".join(unit.text for unit in narrative.overview_units)
        if narrative.overview != joined:
            raise ValueError("n7_overview_mismatch")
        used = set()
        for unit in narrative.overview_units:
            used.update(unit.evidence_ids)
        for section in narrative.sections:
            for block in section.blocks:
                for unit in block.units:
                    used.update(unit.evidence_ids)
                    if any(eid not in known_evidence for eid in unit.evidence_ids):
                        raise ValueError("n7_unknown_evidence")
        if set(narrative.all_evidence_ids) - known_evidence:
            raise ValueError("n7_unknown_evidence")
    return parsed.model_dump()


def n8_validate(config: ProjectConfig, n4: dict, n6: dict, n7: dict, responder, precheck: dict) -> dict:
    if not n7.get("narratives"):
        return {"validation_results": [], "summary": "no drafts"}
    if precheck.get("fatal"):
        return {
            "validation_results": [
                {
                    "proposal_key": item["proposal_key"],
                    "decision": "HOLD",
                    "issues": [
                        {
                            "type": "broken_provenance",
                            "severity": "critical",
                            "affected_text": precheck.get("reason", "precheck"),
                            "evidence_ids": [],
                            "required_correction": "Fix deterministic precheck failures.",
                        }
                    ],
                    "evidence_assessment": "precheck failed",
                    "completeness_assessment": "not reviewed",
                    "coherence_assessment": "not reviewed",
                    "repetition_assessment": "not reviewed",
                    "uncertainty_assessment": "not reviewed",
                    "reason": "deterministic precheck failed",
                }
                for item in n7["narratives"]
            ],
            "summary": "HOLD due to precheck",
        }
    envelope = {
        "node_id": "N8",
        "drafts": n7,
        "evidence": n4.get("events") or [],
        "selected": n6["selected"],
        "precheck": precheck,
        "working_project_context": n6.get("working_project_context"),
    }
    raw = responder.complete_json("N8", _node_prompt(config.vault, "N8"), envelope)
    parsed = parse_node("N8", raw)
    keys = {item["proposal_key"] for item in n7["narratives"]}
    got = {item.proposal_key for item in parsed.validation_results}
    if keys != got:
        raise ValueError("n8_proposal_mismatch")
    return parsed.model_dump()


def n8_precheck(n3: dict, n4: dict, n7: dict, store: ProjectStore | None = None) -> dict:
    events = list(n4.get("events") or [])
    if store is not None:
        known = {item["evidence_id"] for item in events}
        for item in store.evidence():
            if item["evidence_id"] not in known:
                events.append(item)
    evidence_ids = {item["evidence_id"] for item in events}
    versions = {record["source_version_id"]: record for record in (n3.get("records") or [])}
    for event in events:
        text = None
        record = versions.get(event["source_version_id"])
        if record is not None:
            text = record.get("text")
        elif store is not None and store.snapshot_path(event["source_version_id"]).is_file():
            text = store.read_snapshot(event["source_version_id"])
        if text is None or event["quote"] not in text:
            return {"fatal": True, "reason": "quote_or_version_missing"}
    for narrative in n7.get("narratives") or []:
        for evidence_id in narrative.get("all_evidence_ids") or []:
            if evidence_id not in evidence_ids:
                return {"fatal": True, "reason": "unknown_evidence_id"}
        blob = json.dumps(narrative).lower()
        if "publication_value" in blob or "linkedin_potential" in blob:
            return {"fatal": True, "reason": "publication_field"}
    return {"fatal": False, "reason": "ok"}


def n9_commit(config: ProjectConfig, store: ProjectStore, run_id: str, state_bundle: dict, crash_after: str | None = None) -> dict:
    store.init()
    n4 = state_bundle["n4"]
    n5 = state_bundle["n5"]
    n6 = state_bundle["n6"]
    n7 = state_bundle["n7"]
    n8 = state_bundle["n8"]
    n3 = state_bundle["n3"]
    observed = utc_now()
    decisions = {item["proposal_key"]: item for item in n8.get("validation_results") or []}
    selected = {item["proposal"]["proposal_key"]: item for item in n6.get("selected") or []}
    project_state = store.state()
    existing_evidence_ids = {item["evidence_id"] for item in read_jsonl_safe(store.root / "evidence.jsonl")}
    new_evidence = [item for item in store.evidence() if item["evidence_id"] not in existing_evidence_ids]
    for item in n4.get("events") or []:
        if item["evidence_id"] not in existing_evidence_ids and item["evidence_id"] not in {row["evidence_id"] for row in new_evidence}:
            new_evidence.append(item)
    json_files = {}
    text_files = {}
    pending = list(n6.get("pending") or [])
    changed_topics = []
    new_revisions = []
    held = []
    topics_now = {item["topic_id"]: item for item in store.topics()}

    narratives = {item["proposal_key"]: item for item in n7.get("narratives") or []}
    for proposal_key, selected_item in selected.items():
        verdict = decisions.get(proposal_key, {}).get("decision")
        narrative = narratives.get(proposal_key)
        action = selected_item["decision"]["decision"]
        if verdict != "APPROVE" or narrative is None:
            held.append({"proposal_key": proposal_key, "decision": verdict or "HOLD"})
            pending.append({"proposal_key": proposal_key, "reason": verdict or "missing_draft"})
            continue
        if action == "CREATE_TOPIC":
            topic_id = int(project_state["next_topic_id"])
            project_state["next_topic_id"] = topic_id + 1
            created = observed
            revisions = []
            previous = None
        else:
            topic_id = int(selected_item["decision"]["topic_id"])
            current = topics_now[topic_id]
            created = current["created_at"]
            revisions = list(current.get("revisions") or [])
            previous = current.get("current_revision_id")
        rev_n = int(project_state["next_revision_n"])
        project_state["next_revision_n"] = rev_n + 1
        revision_id = f"rev_{rev_n:06d}"
        source_version_ids = sorted(
            {
                event["source_version_id"]
                for event in (n4.get("events") or []) + store.evidence()
                if event["evidence_id"] in set(narrative.get("all_evidence_ids") or [])
            }
        )
        topic = {
            "schema_version": "2.1",
            "record_kind": "pkb_narrative_topic",
            "project_id": config.project_id,
            "topic_id": topic_id,
            "current_revision_id": revision_id,
            "title": selected_item["proposal"]["title"],
            "subject_focus": selected_item["proposal"]["subject_focus"],
            "central_question": selected_item["proposal"]["central_question"],
            "scope_includes": selected_item["proposal"]["scope_includes"],
            "scope_excludes": selected_item["proposal"]["scope_excludes"],
            "related_topic_ids": narrative.get("related_topic_ids") or [],
            "created_at": created,
            "last_revised_at": observed,
            "privacy": conservative_privacy(
                [event.get("privacy", "internal") for event in n4.get("events") or [] if event["evidence_id"] in set(narrative.get("all_evidence_ids") or [])]
                or ["internal"]
            ),
            "status": narrative["status"],
            "status_scope": narrative["status_scope"],
            "component_statuses": narrative.get("component_statuses") or [],
            "current_narrative": {
                "overview_units": narrative.get("overview_units") or [],
                "sections": narrative.get("sections") or [],
                "omitted_sections": narrative.get("omitted_sections") or [],
                "technical_decisions": narrative.get("technical_decisions") or [],
                "development_milestones": narrative.get("development_milestones") or [],
                "limitations": narrative.get("limitations") or [],
                "open_questions": narrative.get("open_questions") or [],
            },
            "evidence_ids": narrative.get("all_evidence_ids") or [],
            "source_version_ids": source_version_ids,
            "history_change_keys": selected_item["proposal"].get("history_change_keys") or [],
            "revisions": revisions
            + [
                {
                    "revision_id": revision_id,
                    "run_id": run_id,
                    "recorded_at": observed,
                    "change_summary": selected_item["decision"]["reason"],
                    "n6_decision": action,
                    "n6_proposal_key": proposal_key,
                    "evidence_ids_added": narrative.get("all_evidence_ids") or [],
                    "evidence_ids_used": narrative.get("all_evidence_ids") or [],
                    "revision_file": f"revisions/topic_{topic_id}/revision_{revision_id}.json",
                    "validation_result": "APPROVE",
                }
            ],
            "render": {
                "view_path": f"views/{config.project_id}/topics/topic_{topic_id}.md",
                "content_hash": "",
            },
        }
        revision = {
            "schema_version": "2.1",
            "record_kind": "pkb_narrative_revision",
            "project_id": config.project_id,
            "topic_id": topic_id,
            "revision_id": revision_id,
            "run_id": run_id,
            "recorded_at": observed,
            "prompt_versions": prompt_hashes(config.vault),
            "model_config": {"provider": "cursor_adapter", "model_id": "auto", "schema_id": "NARRATIVE_REVISION_V2_1"},
            "n6_topic_decision": selected_item["decision"],
            "n5_history_changes": n5.get("changes") or [],
            "approved_n7_narrative": narrative,
            "n8_validation": decisions.get(proposal_key) or {},
            "evidence_snapshot": {
                "evidence_ids": narrative.get("all_evidence_ids") or [],
                "source_version_ids": source_version_ids,
                "exact_citation_index": [],
            },
            "change_summary": topic["revisions"][-1]["change_summary"],
            "previous_revision_id": previous,
            "commit_result": "committed",
        }
        json_files[f"topics/topic_{topic_id}.json"] = topic
        json_files[f"revisions/topic_{topic_id}/revision_{revision_id}.json"] = revision
        topics_now[topic_id] = topic
        changed_topics.append(topic_id)
        new_revisions.append(revision_id)

    evidence_all = store.evidence() + new_evidence
    sources = store.sources().get("sources") or []
    related = {item["topic_id"]: item["title"] for item in topics_now.values()}
    for topic_id, topic in topics_now.items():
        markdown = render_topic(topic, evidence_all, sources, related)
        topic["render"]["content_hash"] = content_hash(markdown)
        json_files[f"topics/topic_{topic_id}.json"] = topic
        text_files[f"views/{config.project_id}/topics/topic_{topic_id}.md"] = markdown
    text_files[f"views/{config.project_id}/index.md"] = render_index(config.project_id, list(topics_now.values()))
    json_files["history/" + run_id + ".json"] = {"n5": n5, "n6": n6, "n8": n8}
    json_files["pending/" + run_id + ".json"] = {"pending": pending, "held": held}
    source_index = dict(project_state.get("source_index") or {})
    signatures = dict(project_state.get("processing_signatures") or {})
    for entry in state_bundle["n1"].get("entry_manifest") or []:
        if entry.get("current_hash"):
            source_index[entry["path"]] = entry["current_hash"]
            signatures[entry["path"]] = processing_signature(entry["current_hash"], config.vault)
    project_state["source_index"] = source_index
    project_state["processing_signatures"] = signatures
    project_state["intermediate_schema_version"] = "2.2-incremental"
    working = state_bundle.get("working_context")
    if working:
        json_files["project_context.json"] = working
    result = "success_changed" if changed_topics else "success_no_changes"
    if held and not changed_topics:
        result = "needs_human_review"
    if state_bundle.get("result_override"):
        result = state_bundle["result_override"]
    if result.startswith("success"):
        project_state["last_successful_run_id"] = run_id
    json_files["project_state.json"] = project_state
    json_files["sources.json"] = store.sources()
    manifest = {
        "run_id": run_id,
        "project_id": config.project_id,
        "result": result,
        "changed_topic_ids": changed_topics,
        "revision_ids": new_revisions,
        "privacy": "internal",
        "recorded_at": observed,
    }
    staged = {
        "json_files": json_files,
        "text_files": text_files,
        "evidence_append": new_evidence,
        "manifest": manifest,
    }
    committed = store.commit(run_id, staged, crash_after=crash_after)
    store.save_state(project_state)
    return committed
