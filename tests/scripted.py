"""Deterministic node responder for synthetic fixtures."""

from __future__ import annotations

from copy import deepcopy


def _claim_from_passage(passage: dict, record: dict, **overrides) -> dict:
    quote = passage["quote_text"].strip().splitlines()
    quote_text = next((line.strip() for line in quote if len(line.strip()) >= 25), passage["quote_text"][:120])
    if quote_text not in record["text"]:
        quote_text = record["text"][: min(len(record["text"]), 80)]
    payload = {
        "event_key": overrides.get("event_key", passage["passage_id"]),
        "title": overrides.get("title", "Fixture claim"),
        "text": overrides.get("text", quote_text),
        "quote": overrides.get("quote", quote_text),
        "source_id": record["source_id"],
        "source_version_id": record["source_version_id"],
        "source_locator": passage["locator"],
        "passage_id": passage["passage_id"],
        "origin": overrides.get("origin", "local_project_record"),
        "document_type": overrides.get("document_type", "design_note"),
        "actor": "unknown",
        "time_or_version": "unknown",
        "claim_scope": overrides.get("claim_scope", "fixture subject"),
        "attribution": overrides.get("attribution", "local_intent"),
        "status": overrides.get("status", "proposed"),
        "asserted_stage_text": overrides.get("asserted_stage_text"),
        "status_basis": overrides.get("status_basis", "Quoted from the supplied passage."),
        "privacy": "internal",
        "evidence_type": overrides.get("evidence_type", "research_question"),
        "problem_or_question": overrides.get("problem_or_question", "What is being investigated?"),
        "technical_details": overrides.get("technical_details", quote_text),
        "reasoning": overrides.get("reasoning", ""),
        "inputs": [],
        "outputs": [],
        "assumptions": [],
        "methods": [],
        "alternatives": [],
        "observations": [],
        "limitations": [],
        "related_claim_keys": [],
        "confidence_note": overrides.get("confidence_note", "Fixture extraction."),
    }
    payload.update({k: v for k, v in overrides.items() if k in payload})
    return payload


class ScriptedResponder:
    def __init__(self, overrides: dict | None = None):
        self.overrides = overrides or {}
        self.calls = []
        self.n8_queue = list(self.overrides.get("n8_queue") or [])

    def complete_json(self, node_id: str, prompt: str, envelope: dict) -> dict:
        self.calls.append(node_id)
        if node_id in self.overrides.get("raise_on", {}):
            raise ValueError(self.overrides["raise_on"][node_id])
        if node_id in self.overrides:
            value = self.overrides[node_id]
            return deepcopy(value() if callable(value) else value)
        if node_id == "N2":
            refs = envelope.get("references") or []
            return {
                "references": [
                    {
                        "reference_id": item["reference_id"],
                        "decision": "FOLLOW",
                        "reason": "scripted follow",
                        "relevance": "fixture",
                        "needed_context": "read file",
                    }
                    for item in refs
                ],
                "unresolved": [],
                "notes": "",
            }
        if node_id == "N4":
            claims = []
            for record in envelope.get("source_manifest") or []:
                text = ""
                # passages include quote_text; reconstruct a source text stand-in
                passages = record.get("available_passages") or []
                joined = "\n".join(p.get("quote_text") or "" for p in passages)
                record = {**record, "text": joined}
                for passage in passages:
                    override = (self.overrides.get("n4_by_path") or {}).get(record.get("resolved_uri"), {})
                    if self.overrides.get("skip_n4"):
                        continue
                    claims.append(_claim_from_passage(passage, record, **override))
                    if self.overrides.get("one_claim"):
                        break
                if self.overrides.get("one_claim") and claims:
                    break
            if self.overrides.get("bad_quote") and claims:
                claims[0]["quote"] = "this quote is not in the source text at all"
            if self.overrides.get("force_status") and claims:
                claims[0]["status"] = self.overrides["force_status"]
            return {"claims": claims, "unresolved_questions": [], "extraction_notes": "scripted"}
        if node_id == "N5":
            events = envelope.get("new_events") or []
            if self.overrides.get("n5_unchanged"):
                return {
                    "changes": [],
                    "unchanged_event_keys": [item["event_key"] for item in events],
                    "contradictions": [],
                    "unresolved_questions": [],
                    "project_summary_update": "",
                }
            changes = []
            for index, event in enumerate(events, start=1):
                changes.append(
                    {
                        "change_key": f"chg_{index:03d}",
                        "change_type": self.overrides.get("change_type", "new_question"),
                        "new_event_keys": [event["event_key"]],
                        "existing_event_keys": [],
                        "existing_topic_ids": [],
                        "description": event["text"],
                        "what_changed": event["text"],
                        "why_it_matters": "fixture",
                        "stated_reason": "",
                        "reason_is_hypothesis": False,
                        "reason_support_type": None,
                        "evidence_ids": [event["evidence_id"]],
                        "status_before": None,
                        "status_after": event["status"],
                        "temporal_note": "undated",
                        "limitations": [],
                    }
                )
            contradictions = self.overrides.get("contradictions") or []
            return {
                "changes": changes,
                "unchanged_event_keys": [],
                "contradictions": contradictions,
                "unresolved_questions": [],
                "project_summary_update": "Fixture history update.",
            }
        if node_id == "N6":
            evidence = envelope.get("evidence") or []
            existing = envelope.get("existing_topics") or []
            action = self.overrides.get("n6_action")
            if action is None:
                action = "APPEND_REVISION" if existing else "CREATE_TOPIC"
            if self.overrides.get("n6_noop") or not evidence:
                return {
                    "topic_proposals": [],
                    "topic_decisions": [],
                    "rejected_candidates": [],
                    "no_topic_reason": "No topic change.",
                }
            proposals = []
            decisions = []
            groups = self.overrides.get("n6_groups")
            if groups:
                for index, group in enumerate(groups, start=1):
                    key = f"p{index}"
                    ids = group["evidence_ids"]
                    proposals.append(_proposal(key, group.get("title", f"Topic {index}"), ids, evidence))
                    decisions.append(_decision(key, group.get("action", "CREATE_TOPIC"), group.get("topic_id"), ids))
            else:
                ids = [item["evidence_id"] for item in evidence]
                proposals.append(_proposal("p1", self.overrides.get("title", "Fixture topic"), ids, evidence))
                topic_id = existing[0]["topic_id"] if action == "APPEND_REVISION" and existing else None
                decisions.append(_decision("p1", action, topic_id, ids))
            return {
                "topic_proposals": proposals,
                "topic_decisions": decisions,
                "rejected_candidates": [],
                "no_topic_reason": "",
            }
        if node_id in {"N7", "N7R"}:
            selected = envelope.get("selected") or []
            evidence = {item["evidence_id"]: item for item in envelope.get("evidence") or []}
            narratives = []
            for item in selected:
                proposal = item["proposal"]
                ids = proposal["evidence_ids"] or list(evidence)
                first = evidence[ids[0]]
                sentence = self.overrides.get("n7_sentence") or first["text"]
                if self.overrides.get("n7_unsupported"):
                    sentence = "The project validated a 99% accuracy result."
                unit = {
                    "text": sentence if sentence.endswith(".") else sentence + ".",
                    "evidence_ids": ids[:1],
                    "epistemic_mode": "established",
                    "stage_scope": first["status"],
                }
                narratives.append(
                    {
                        "proposal_key": proposal["proposal_key"],
                        "existing_topic_id": item["decision"].get("topic_id"),
                        "title": proposal["title"],
                        "subject_focus": proposal["subject_focus"],
                        "central_question": proposal["central_question"],
                        "status": first["status"],
                        "status_scope": "Fixture scope for the main investigation.",
                        "component_statuses": [
                            {
                                "component": "fixture",
                                "status": first["status"],
                                "evidence_ids": ids[:1],
                                "scope_note": "component only",
                            }
                        ],
                        "overview": unit["text"],
                        "overview_units": [unit],
                        "sections": [
                            {
                                "section_key": "s1",
                                "heading": "Guiding question and project context",
                                "purpose": "state the subject",
                                "blocks": [{"block_kind": "paragraph", "units": [unit], "artifact_source_ids": []}],
                            }
                        ],
                        "omitted_sections": [],
                        "technical_decisions": [],
                        "development_milestones": [],
                        "limitations": [],
                        "open_questions": [],
                        "related_topic_ids": [],
                        "all_evidence_ids": ids[:1],
                    }
                )
            payload = {"narratives": narratives, "updated_project_summary": "fixture", "unresolved_questions": []}
            if node_id == "N7R":
                payload["repair_summary"] = [{"issue_type": "weak_explanation", "resolution": "rewrote from same evidence"}]
                if self.overrides.get("repair_sentence"):
                    for narrative in payload["narratives"]:
                        text = self.overrides["repair_sentence"]
                        narrative["overview"] = text
                        narrative["overview_units"][0]["text"] = text
                        narrative["sections"][0]["blocks"][0]["units"][0]["text"] = text
            return payload
        if node_id == "N8":
            drafts = (envelope.get("drafts") or {}).get("narratives") or []
            if self.n8_queue:
                decision = self.n8_queue.pop(0)
            else:
                decision = self.overrides.get("n8_decision", "APPROVE")
            results = []
            for draft in drafts:
                issues = []
                if decision != "APPROVE":
                    issues = [
                        {
                            "type": "unsupported_claim" if decision == "HOLD" else "weak_explanation",
                            "severity": "critical" if decision == "HOLD" else "major",
                            "affected_text": draft["overview"],
                            "evidence_ids": draft.get("all_evidence_ids") or [],
                            "required_correction": "Repair from the same evidence.",
                        }
                    ]
                results.append(
                    {
                        "proposal_key": draft["proposal_key"],
                        "decision": decision,
                        "issues": issues,
                        "evidence_assessment": "scripted",
                        "completeness_assessment": "scripted",
                        "coherence_assessment": "scripted",
                        "repetition_assessment": "none material",
                        "uncertainty_assessment": "scripted",
                        "reason": decision,
                    }
                )
            return {"validation_results": results, "summary": decision}
        return {"status": "ok"}


def _proposal(key, title, ids, evidence):
    return {
        "proposal_key": key,
        "title": title,
        "subject_description": title,
        "subject_focus": title,
        "central_question": title,
        "scope_includes": [title],
        "scope_excludes": [],
        "origin_event_keys": [item["event_key"] for item in evidence if item["evidence_id"] in ids],
        "history_change_keys": [],
        "evidence_ids": ids,
        "signals_satisfied": ["bounded_question"],
        "related_existing_topic_ids": [],
        "usefulness_or_interest_basis": "fixture subject",
        "limitations_to_scope": [],
    }


def _decision(key, action, topic_id, ids):
    return {
        "proposal_key": key,
        "decision": action,
        "topic_id": topic_id,
        "reason": action,
        "matched_existing_topic_ids": [topic_id] if topic_id else [],
        "match_basis": "fixture",
        "match_dimensions": {
            "same_question": None,
            "same_mechanism": None,
            "same_evidence": None,
            "same_history": None,
            "same_scope": None,
        },
        "supporting_evidence_ids": ids,
        "uncertainty_note": "",
    }
