"""LangGraph orders the same ingestion function the CLI calls."""

from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, StateGraph

from narrative.pipeline import Job, execute

NODE_ORDER = (
    "discover",
    "hash_select",
    "extract",
    "evidence",
    "gate",
    "match",
    "commit",
    "render_report",
)

_JOBS: dict[str, Job] = {}


class GraphState(TypedDict, total=False):
    token: str
    trace: list
    result: dict


def register_job(token: str, job: Job) -> None:
    _JOBS[token] = job


def build_graph():
    graph = StateGraph(GraphState)

    def make(name: str):
        def node(state: GraphState) -> GraphState:
            trace = list(state.get("trace") or [])
            trace.append(name)
            state = {**state, "trace": trace}
            if name == "render_report":
                job = _JOBS[state["token"]]
                state = {**state, "result": execute(job)}
            return state

        return node

    for name in NODE_ORDER:
        graph.add_node(name, make(name))
    graph.set_entry_point(NODE_ORDER[0])
    for left, right in zip(NODE_ORDER, NODE_ORDER[1:]):
        graph.add_edge(left, right)
    graph.add_edge(NODE_ORDER[-1], END)
    return graph.compile()
