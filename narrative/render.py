"""Deterministic Markdown renderer from approved topic JSON."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def _escape(text: str) -> str:
    return text.replace("<", "&lt;").replace(">", "&gt;")


def _yaml(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def citation_index(narrative: dict, evidence_by_id: dict[str, dict], sources_by_version: dict[str, dict]) -> tuple[dict[str, str], list[dict]]:
    labels: dict[str, str] = {}
    rows: list[dict] = []
    order: list[str] = []

    def consider(evidence_id: str) -> None:
        event = evidence_by_id.get(evidence_id)
        if not event:
            return
        version = event["source_version_id"]
        if version not in labels:
            labels[version] = f"S{len(labels) + 1}"
            order.append(version)
            source = sources_by_version.get(version, {})
            rows.append(
                {
                    "label": labels[version],
                    "path": source.get("resolved_uri") or event.get("resolved_uri") or "",
                    "locator": event.get("quote_locator") or event.get("source_locator") or "",
                    "source_version_id": version,
                    "hash": source.get("content_sha256") or "",
                    "observed_at": source.get("observed_at") or "",
                    "origin": event.get("origin") or source.get("origin") or "",
                }
            )

    for unit in narrative.get("overview_units") or []:
        for evidence_id in unit.get("evidence_ids") or []:
            consider(evidence_id)
    for section in narrative.get("sections") or []:
        for block in section.get("blocks") or []:
            for unit in block.get("units") or []:
                for evidence_id in unit.get("evidence_ids") or []:
                    consider(evidence_id)
    for key in ("technical_decisions", "development_milestones", "limitations", "open_questions"):
        for item in narrative.get(key) or []:
            for evidence_id in item.get("evidence_ids") or []:
                consider(evidence_id)
    return labels, rows


def _cite(unit: dict, evidence_by_id: dict[str, dict], labels: dict[str, str]) -> str:
    marks = []
    for evidence_id in unit.get("evidence_ids") or []:
        event = evidence_by_id.get(evidence_id)
        if not event:
            continue
        label = labels.get(event["source_version_id"])
        if label and f"[{label}]" not in marks:
            marks.append(f"[{label}]")
    suffix = (" " + "".join(marks)) if marks else ""
    return _escape(unit.get("text") or "") + suffix


def render_topic(topic: dict, evidence: list[dict], sources: list[dict], related: dict[int, str] | None = None) -> str:
    evidence_by_id = {item["evidence_id"]: item for item in evidence}
    sources_by_version = {}
    for source in sources:
        for version in source.get("versions", []):
            sources_by_version[version["source_version_id"]] = {
                **source,
                **version,
            }
        if source.get("source_version_id"):
            sources_by_version[source["source_version_id"]] = source
    narrative = topic["current_narrative"]
    labels, rows = citation_index(narrative, evidence_by_id, sources_by_version)
    overview = " ".join(_cite(unit, evidence_by_id, labels) for unit in narrative.get("overview_units") or [])
    lines = [
        "---",
        'schema_version: "2.1"',
        'record_kind: "pkb_narrative_topic_view"',
        f'project_id: {_yaml(topic["project_id"])}',
        f'topic_id: {topic["topic_id"]}',
        f'current_revision_id: {_yaml(topic["current_revision_id"])}',
        f'privacy: {_yaml(topic["privacy"])}',
        f'status: {_yaml(topic["status"])}',
        f'last_revised_at: {_yaml(topic["last_revised_at"])}',
        f"source_count: {len(rows)}",
        "---",
        "",
        f"# {_escape(topic['title'])}",
        "",
        f"> **Current understanding:** {overview}",
        ">",
        f"> **Status and scope:** {_escape(topic.get('status_scope') or topic['status'])}",
        "",
    ]
    heading_map = []
    for section in narrative.get("sections") or []:
        heading_map.append(section)
    if heading_map:
        for section in heading_map:
            units_exist = any(block.get("units") for block in section.get("blocks") or [])
            if not units_exist:
                continue
            lines.append(f"## {_escape(section['heading'])}")
            lines.append("")
            for block in section.get("blocks") or []:
                kind = block.get("block_kind")
                rendered = [_cite(unit, evidence_by_id, labels) for unit in block.get("units") or []]
                if not rendered:
                    continue
                if kind == "bullets":
                    lines.extend(f"- {item}" for item in rendered)
                elif kind == "steps":
                    lines.extend(f"{index}. {item}" for index, item in enumerate(rendered, start=1))
                else:
                    lines.append(" ".join(rendered))
                lines.append("")
    if narrative.get("technical_decisions"):
        lines.append("## Decisions, alternatives, and tradeoffs")
        lines.append("")
        for item in narrative["technical_decisions"]:
            cite_unit = {"text": item["decision"], "evidence_ids": item.get("evidence_ids") or []}
            lines.append(f"- {_cite(cite_unit, evidence_by_id, labels)}")
        lines.append("")
    if narrative.get("development_milestones"):
        lines.append("## Development history and revisions")
        lines.append("")
        for item in narrative["development_milestones"]:
            cite_unit = {"text": f"{item.get('temporal_label')}: {item.get('development')}", "evidence_ids": item.get("evidence_ids") or []}
            lines.append(f"- {_cite(cite_unit, evidence_by_id, labels)}")
        lines.append("")
    limits = list(narrative.get("limitations") or []) + [
        {"description": item["question"], "evidence_ids": item.get("evidence_ids") or []}
        for item in narrative.get("open_questions") or []
    ]
    if limits:
        lines.append("## Current limitations and unresolved questions")
        lines.append("")
        for item in limits:
            cite_unit = {"text": item.get("description") or item.get("question") or "", "evidence_ids": item.get("evidence_ids") or []}
            lines.append(f"- {_cite(cite_unit, evidence_by_id, labels)}")
        lines.append("")
    related = related or {}
    related_ids = [topic_id for topic_id in topic.get("related_topic_ids") or [] if topic_id in related]
    if related_ids:
        lines.append("## Related topics")
        lines.append("")
        for topic_id in related_ids:
            lines.append(f"- [{_escape(related[topic_id])}](topic_{topic_id}.md)")
        lines.append("")
    lines.append("## Evidence and sources")
    lines.append("")
    for row in rows:
        lines.append(
            f"- **[{row['label']}]** `{row['path']}` — `{row['locator']}`; source version `{row['source_version_id']}`; hash `{row['hash']}`; observed `{row['observed_at']}`; source origin `{row['origin']}`."
        )
    lines.append("")
    lines.append("## Topic revision history")
    lines.append("")
    lines.append("| Revision | Recorded | What changed | Decision / status |")
    lines.append("|---|---|---|---|")
    for rev in topic.get("revisions") or []:
        lines.append(
            f"| `{rev['revision_id']}` | {rev.get('recorded_at','')} | {_escape(rev.get('change_summary') or '')} | {rev.get('n6_decision')} · {rev.get('validation_result')} |"
        )
    lines.append("")
    return "\n".join(lines)


def render_index(project_id: str, topics: list[dict]) -> str:
    lines = [f"# {project_id} topics", ""]
    for topic in topics:
        lines.append(f"- [{topic['title']}](topics/topic_{topic['topic_id']}.md) — `{topic['status']}`")
    lines.append("")
    return "\n".join(lines)


def content_hash(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_views(vault: Path, project_id: str, topics: list[dict], evidence: list[dict], sources: list[dict]) -> dict:
    views = vault / "views" / project_id
    topic_dir = views / "topics"
    topic_dir.mkdir(parents=True, exist_ok=True)
    related = {item["topic_id"]: item["title"] for item in topics}
    hashes = {}
    for topic in topics:
        text = render_topic(topic, evidence, sources, related)
        path = topic_dir / f"topic_{topic['topic_id']}.md"
        if path.is_file() and path.read_text(encoding="utf-8") == text:
            hashes[str(topic["topic_id"])] = content_hash(text)
            continue
        path.write_text(text, encoding="utf-8")
        hashes[str(topic["topic_id"])] = content_hash(text)
    index = render_index(project_id, topics)
    (views / "index.md").write_text(index, encoding="utf-8")
    return hashes
