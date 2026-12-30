"""LangGraph with a per-file N3-N5b loop, then v2.1 N6-N9."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from narrative import nodes
from narrative.storage import write_json


class GraphState(TypedDict, total=False):
    config: Any
    store: Any
    responder: Any
    run_id: str
    mode: str
    crash_after: str | None
    n1: dict
    n2: dict
    n3: dict
    n4: dict
    n5: dict
    n5b: dict
    n6: dict
    n7: dict
    n8: dict
    n9: dict
    queue: list
    queue_index: int
    working_context: dict
    accumulated_events: list
    accumulated_changes: list
    rejected_candidates: list
    result: dict
    repair_used: bool
    trace: list
    file_trace: list


def _trace(state: GraphState, name: str) -> list:
    trace = list(state.get("trace") or [])
    trace.append(name)
    return trace


def build_graph():
    graph = StateGraph(GraphState)

    def n1(state: GraphState) -> dict:
        payload = nodes.n1_select(state["config"], state["store"], state["mode"])
        result = None
        if payload["no_change"]:
            result = {
                "status": "success_no_changes",
                "run_id": state["run_id"],
                "project_id": state["config"].project_id,
                "topics": len(state["store"].topics()),
                "revisions": 0,
                "model_calls": 0,
            }
        return {"n1": payload, "trace": _trace(state, "N1"), "result": result}

    def n2(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N2_skipped")}
        return {
            "n2": nodes.n2_discover_and_triage(state["config"], state["n1"], state.get("responder")),
            "trace": _trace(state, "N2"),
        }

    def prepare_queue(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "QUEUE_skipped")}
        store = state["store"]
        run_id = state["run_id"]
        queue = []
        seen = set()
        working = store.load_working_context(run_id)
        processed_versions = set(working.get("processed_source_version_ids") or [])
        processed_versions.update(store.project_context().get("processed_source_version_ids") or [])
        for entry in state["n1"].get("changed_entries") or []:
            if entry.get("abs_path") and entry.get("current_hash"):
                already = False
                processing = store.root / "processing"
                report_payload = None
                if processing.is_dir():
                    for report_path in processing.rglob("*.json"):
                        payload = json.loads(report_path.read_text(encoding="utf-8"))
                        if (payload.get("identity") or {}).get("source_uri") == entry["path"]:
                            report_payload = payload
                            break
                if report_payload:
                    version_id = (report_payload.get("identity") or {}).get("source_version_id")
                    source_evidence = [
                        item for item in store.evidence() if item.get("source_version_id") == version_id
                    ]
                    if version_id and (source_evidence or version_id in processed_versions):
                        already = True
                if already:
                    seen.add(entry["path"])
                    continue
                queue.append(entry)
                seen.add(entry["path"])
        _ = processed_versions
        n1_paths = {item.get("path"): item for item in state["n1"].get("entry_manifest") or []}
        for decision in (state.get("n2") or {}).get("decisions") or []:
            if decision.get("decision") != "FOLLOW":
                continue
            source = Path(nodes.n1_path(state["config"], decision["from_path"]))
            resolved = nodes._resolve_link(state["config"], source, decision["target"], decision["link_type"])
            if resolved is None:
                continue
            rel = nodes._rel(resolved, state["config"])
            if rel in seen:
                continue
            digest = None
            if resolved.is_file():
                from shared.hashing import sha256_file

                digest = "sha256:" + sha256_file(resolved)
            queue.append(
                {
                    "path": rel,
                    "abs_path": str(resolved),
                    "status": "followed",
                    "current_hash": digest,
                    "previous_hash": (n1_paths.get(rel) or {}).get("previous_hash"),
                }
            )
            seen.add(rel)
        write_json(
            store.queue_path(run_id),
            {
                "run_id": run_id,
                "items": [
                    {"path": item["path"], "status": "pending", "current_hash": item.get("current_hash")}
                    for item in queue
                ],
            },
        )
        working = store.load_working_context(run_id)
        return {
            "queue": queue,
            "queue_index": 0,
            "working_context": working,
            "accumulated_events": [],
            "accumulated_changes": [],
            "rejected_candidates": [],
            "file_trace": [],
            "trace": _trace(state, "QUEUE"),
        }

    def n3(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N3_skipped")}
        queue = state.get("queue") or []
        index = int(state.get("queue_index") or 0)
        if index >= len(queue):
            return {"trace": _trace(state, "N3_done")}
        entry = queue[index]
        payload = nodes.n3_gather_one(state["config"], state["store"], entry, state.get("n2") or {"decisions": []})
        result = None
        if payload.get("essential_failure"):
            result = {"status": "partial_failure", "reason": "essential_source_inaccessible", "run_id": state["run_id"]}
        return {"n3": payload, "trace": _trace(state, "N3"), "result": result or state.get("result")}

    def n4(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N4_skipped")}
        payload = nodes.n4_extract(state["config"], state["store"], state["n3"], state["responder"])
        rejected = list(state.get("rejected_candidates") or []) + list(payload.get("rejected_candidates") or [])
        events = list(state.get("accumulated_events") or []) + list(payload.get("events") or [])
        return {
            "n4": payload,
            "accumulated_events": events,
            "rejected_candidates": rejected,
            "trace": _trace(state, "N4"),
        }

    def n5(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N5_skipped")}
        payload = nodes.n5_compare(
            state["config"],
            state["store"],
            state["n3"],
            state["n4"],
            state["responder"],
            state.get("working_context") or {},
        )
        changes = list(state.get("accumulated_changes") or []) + list(payload.get("changes") or [])
        return {"n5": payload, "accumulated_changes": changes, "trace": _trace(state, "N5")}

    def n5b(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N5b_skipped")}
        payload = nodes.n5b_accumulate(
            state["config"],
            state["store"],
            state["n4"],
            state["n5"],
            state["responder"],
            state.get("working_context") or {},
        )
        return {"n5b": payload, "working_context": payload["working_context"], "trace": _trace(state, "N5b")}

    def commit_file(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "COMMIT_skipped")}
        store = state["store"]
        run_id = state["run_id"]
        record = state["n3"]["records"][0]
        report = state["n5"]["document_report"]
        digest = record["content_sha256"]
        contract = nodes.contract_signature(state["config"].vault)[:16]
        store.write_report(record["source_id"], digest, contract, report)
        store.stage_evidence(state["n4"].get("events") or [])
        store.commit_staged_evidence()
        store.save_working_context(run_id, state["working_context"])
        store.append_journal(
            run_id,
            {
                "source_id": record["source_id"],
                "source_version_id": record["source_version_id"],
                "status": "complete",
                "context_revision": state["working_context"].get("context_revision"),
            },
        )
        if state.get("crash_after") == "file_commit":
            raise RuntimeError("injected_crash_file_commit")
        queue_doc = store.queue_path(run_id)
        payload = {"run_id": run_id, "items": []}
        if queue_doc.is_file():
            import json

            payload = json.loads(queue_doc.read_text(encoding="utf-8"))
        index = int(state.get("queue_index") or 0)
        if index < len(payload.get("items") or []):
            payload["items"][index]["status"] = "complete"
        write_json(queue_doc, payload)
        file_trace = list(state.get("file_trace") or [])
        file_trace.append(record["source_version_id"])
        return {
            "queue_index": index + 1,
            "file_trace": file_trace,
            "trace": _trace(state, "COMMIT_FILE"),
        }

    def n6(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N6_skipped")}
        n4 = {"events": state.get("accumulated_events") or state["store"].evidence()}
        n5 = {"changes": state.get("accumulated_changes") or [], "contradictions": [], "unresolved_questions": []}
        payload = nodes.n6_curate(
            state["config"],
            state["store"],
            n4,
            n5,
            state["responder"],
            state.get("working_context"),
        )
        payload["run_id"] = state["run_id"]
        payload["working_project_context"] = state.get("working_context")
        return {"n4": n4, "n5": n5, "n6": payload, "trace": _trace(state, "N6")}

    def n7(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N7_skipped")}
        return {
            "n7": nodes.n7_synthesize(
                state["config"],
                state["store"],
                state["n4"],
                state["n5"],
                state["n6"],
                state["responder"],
            ),
            "trace": _trace(state, "N7"),
        }

    def n8(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N8_skipped")}
        n3 = {"records": []}
        precheck = nodes.n8_precheck(n3, state["n4"], state.get("n7") or {"narratives": []}, state["store"])
        payload = nodes.n8_validate(
            state["config"],
            state["n4"],
            state["n6"],
            state.get("n7") or {"narratives": []},
            state["responder"],
            precheck,
        )
        revise = [item for item in payload.get("validation_results") or [] if item["decision"] == "REVISE"]
        n7_payload = state.get("n7")
        repair_used = bool(state.get("repair_used"))
        if revise and not repair_used:
            n7_payload = nodes.n7_synthesize(
                state["config"],
                state["store"],
                state["n4"],
                state["n5"],
                state["n6"],
                state["responder"],
                repair={"issues": revise, "revision_attempt": 1, "prior": state.get("n7")},
            )
            precheck = nodes.n8_precheck(n3, state["n4"], n7_payload, state["store"])
            payload = nodes.n8_validate(
                state["config"],
                state["n4"],
                state["n6"],
                n7_payload,
                state["responder"],
                precheck,
            )
            repair_used = True
            for item in payload.get("validation_results") or []:
                if item["decision"] == "REVISE":
                    item["decision"] = "HOLD"
                    item["reason"] = "bounded repair exhausted"
        return {"n7": n7_payload, "n8": payload, "repair_used": repair_used, "trace": _trace(state, "N8")}

    def n9(state: GraphState) -> dict:
        if state.get("result") and state["result"].get("status") == "success_no_changes":
            return {"n9": state["result"], "trace": _trace(state, "N9_noop")}
        if state.get("result") and state["result"].get("status") in {"partial_failure", "blocked_policy", "failed_execution"}:
            return {"n9": state["result"], "trace": _trace(state, "N9_blocked")}
        bundle = {
            "n1": state["n1"],
            "n3": state.get("n3") or {"records": []},
            "n4": state.get("n4") or {"events": []},
            "n5": state.get("n5") or {},
            "n6": state.get("n6") or {"selected": [], "pending": []},
            "n7": state.get("n7") or {"narratives": []},
            "n8": state.get("n8") or {"validation_results": []},
            "working_context": state.get("working_context"),
        }
        manifest = nodes.n9_commit(
            state["config"],
            state["store"],
            state["run_id"],
            bundle,
            crash_after=state.get("crash_after") if state.get("crash_after") in {"staging", "files"} else None,
        )
        result = {
            "status": manifest["result"],
            "run_id": state["run_id"],
            "project_id": state["config"].project_id,
            "topics": len(state["store"].topics()),
            "revisions": len(manifest.get("revision_ids") or []),
            "changed_topic_ids": manifest.get("changed_topic_ids") or [],
        }
        return {"n9": manifest, "result": result, "trace": _trace(state, "N9")}

    def route_after_n1(state: GraphState) -> str:
        if state.get("result"):
            return "end"
        return "n2"

    def route_after_queue(state: GraphState) -> str:
        if state.get("result"):
            return "end"
        if not (state.get("queue") or []):
            return "n6"
        return "n3"

    def route_after_commit(state: GraphState) -> str:
        if state.get("result"):
            return "end"
        if int(state.get("queue_index") or 0) < len(state.get("queue") or []):
            return "n3"
        return "n6"

    graph.add_node("N1", n1)
    graph.add_node("N2", n2)
    graph.add_node("QUEUE", prepare_queue)
    graph.add_node("N3", n3)
    graph.add_node("N4", n4)
    graph.add_node("N5", n5)
    graph.add_node("N5b", n5b)
    graph.add_node("COMMIT_FILE", commit_file)
    graph.add_node("N6", n6)
    graph.add_node("N7", n7)
    graph.add_node("N8", n8)
    graph.add_node("N9", n9)
    graph.set_entry_point("N1")
    graph.add_conditional_edges("N1", route_after_n1, {"n2": "N2", "end": END})
    graph.add_edge("N2", "QUEUE")
    graph.add_conditional_edges("QUEUE", route_after_queue, {"n3": "N3", "n6": "N6", "end": END})
    graph.add_edge("N3", "N4")
    graph.add_edge("N4", "N5")
    graph.add_edge("N5", "N5b")
    graph.add_edge("N5b", "COMMIT_FILE")
    graph.add_conditional_edges("COMMIT_FILE", route_after_commit, {"n3": "N3", "n6": "N6", "end": END})
    graph.add_edge("N6", "N7")
    graph.add_edge("N7", "N8")
    graph.add_edge("N8", "N9")
    graph.add_edge("N9", END)
    return graph.compile()
