"""Nine-node StateGraph. Each node executes real work and returns an owned delta."""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, StateGraph

from narrative import nodes

NODE_ORDER = ("N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8", "N9")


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
    n6: dict
    n7: dict
    n8: dict
    n9: dict
    result: dict
    repair_used: bool
    trace: list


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
            }
        return {"n1": payload, "trace": _trace(state, "N1"), "result": result}

    def n2(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N2_skipped")}
        return {"n2": nodes.n2_discover_and_triage(state["config"], state["n1"], state.get("responder")), "trace": _trace(state, "N2")}

    def n3(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N3_skipped")}
        payload = nodes.n3_gather(state["config"], state["store"], state["n1"], state["n2"])
        result = None
        if payload.get("essential_failure"):
            result = {"status": "partial_failure", "reason": "essential_source_inaccessible", "run_id": state["run_id"]}
        return {"n3": payload, "trace": _trace(state, "N3"), "result": result or state.get("result")}

    def n4(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N4_skipped")}
        return {"n4": nodes.n4_extract(state["config"], state["store"], state["n3"], state["responder"]), "trace": _trace(state, "N4")}

    def n5(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N5_skipped")}
        return {"n5": nodes.n5_compare(state["config"], state["store"], state["n4"], state["responder"]), "trace": _trace(state, "N5")}

    def n6(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N6_skipped")}
        return {"n6": nodes.n6_curate(state["config"], state["store"], state["n4"], state["n5"], state["responder"]), "trace": _trace(state, "N6")}

    def n7(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N7_skipped")}
        return {
            "n7": nodes.n7_synthesize(state["config"], state["store"], state["n4"], state["n5"], state["n6"], state["responder"]),
            "trace": _trace(state, "N7"),
        }

    def n8(state: GraphState) -> dict:
        if state.get("result"):
            return {"trace": _trace(state, "N8_skipped")}
        precheck = nodes.n8_precheck(state["n3"], state["n4"], state.get("n7") or {"narratives": []})
        payload = nodes.n8_validate(state["config"], state["n4"], state["n6"], state.get("n7") or {"narratives": []}, state["responder"], precheck)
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
            precheck = nodes.n8_precheck(state["n3"], state["n4"], n7_payload)
            payload = nodes.n8_validate(state["config"], state["n4"], state["n6"], n7_payload, state["responder"], precheck)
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
            "n3": state["n3"],
            "n4": state.get("n4") or {"events": []},
            "n5": state.get("n5") or {},
            "n6": state.get("n6") or {"selected": [], "pending": []},
            "n7": state.get("n7") or {"narratives": []},
            "n8": state.get("n8") or {"validation_results": []},
        }
        manifest = nodes.n9_commit(state["config"], state["store"], state["run_id"], bundle, crash_after=state.get("crash_after"))
        result = {
            "status": manifest["result"],
            "run_id": state["run_id"],
            "project_id": state["config"].project_id,
            "topics": len(state["store"].topics()),
            "revisions": len(manifest.get("revision_ids") or []),
            "changed_topic_ids": manifest.get("changed_topic_ids") or [],
        }
        return {"n9": manifest, "result": result, "trace": _trace(state, "N9")}

    graph.add_node("N1", n1)
    graph.add_node("N2", n2)
    graph.add_node("N3", n3)
    graph.add_node("N4", n4)
    graph.add_node("N5", n5)
    graph.add_node("N6", n6)
    graph.add_node("N7", n7)
    graph.add_node("N8", n8)
    graph.add_node("N9", n9)
    graph.set_entry_point("N1")
    graph.add_edge("N1", "N2")
    graph.add_edge("N2", "N3")
    graph.add_edge("N3", "N4")
    graph.add_edge("N4", "N5")
    graph.add_edge("N5", "N6")
    graph.add_edge("N6", "N7")
    graph.add_edge("N7", "N8")
    graph.add_edge("N8", "N9")
    graph.add_edge("N9", END)
    return graph.compile()
