"""Strict v2.1 Pydantic contracts. extra=forbid on every model."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

STATUSES = ("proposed", "researched", "prototyped", "implemented", "tested", "validated")
PRIVACY = ("internal", "restricted", "unknown")
ORIGINS = (
    "local_project_record",
    "local_code",
    "local_test_or_result",
    "local_user_interpretation",
    "third_party_reference",
    "derived_summary",
)
ATTRIBUTIONS = (
    "local_intent",
    "local_observation",
    "local_interpretation",
    "third_party_source",
    "user_correction",
)
EVIDENCE_TYPES = (
    "research_question",
    "method",
    "design_decision",
    "technical_constraint",
    "implementation",
    "test_observation",
    "failure",
    "negative_result",
    "assumption",
    "external_research_result",
    "correction",
    "supporting_configuration",
)
CHANGE_TYPES = (
    "new_question",
    "new_approach",
    "refined_method",
    "new_evidence",
    "implementation_progress",
    "test_result",
    "failure_observed",
    "approach_superseded",
    "decision_reversal",
    "scope_change",
    "contradiction_identified",
    "clarification",
)
N6_ACTIONS = ("CREATE_TOPIC", "APPEND_REVISION", "NO_OP", "UNCERTAIN")
N8_DECISIONS = ("APPROVE", "REVISE", "HOLD")
N2_DECISIONS = ("FOLLOW", "SKIP", "HOLD")
RUN_RESULTS = (
    "success_changed",
    "success_no_changes",
    "partial_failure",
    "blocked_policy",
    "failed_execution",
    "needs_human_review",
)


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class N2Reference(StrictModel):
    reference_id: str
    decision: Literal["FOLLOW", "SKIP", "HOLD"]
    reason: str
    relevance: str
    needed_context: str


class N2Unresolved(StrictModel):
    reference_id: str
    question: str
    required_action: str


class N2Response(StrictModel):
    references: list[N2Reference]
    unresolved: list[N2Unresolved]
    notes: str


class N4Claim(StrictModel):
    event_key: str
    title: str
    text: str
    quote: str
    source_id: str
    source_version_id: str
    source_locator: str
    passage_id: str
    origin: str
    document_type: str
    actor: str
    time_or_version: str
    claim_scope: str
    attribution: str
    status: Literal["proposed", "researched", "prototyped", "implemented", "tested", "validated"]
    asserted_stage_text: str | None
    status_basis: str
    privacy: Literal["internal", "restricted", "unknown"]
    evidence_type: str
    problem_or_question: str
    technical_details: str
    reasoning: str
    inputs: list[str]
    outputs: list[str]
    assumptions: list[str]
    methods: list[str]
    alternatives: list[str]
    observations: list[str]
    limitations: list[str]
    related_claim_keys: list[str]
    confidence_note: str


class N4Unresolved(StrictModel):
    question: str
    related_event_keys: list[str]
    needed_evidence: list[str]
    consequence: str


class N4Response(StrictModel):
    claims: list[N4Claim]
    unresolved_questions: list[N4Unresolved]
    extraction_notes: str


class N5Change(StrictModel):
    change_key: str
    change_type: str
    new_event_keys: list[str]
    existing_event_keys: list[str]
    existing_topic_ids: list[int]
    description: str
    what_changed: str
    why_it_matters: str
    stated_reason: str
    reason_is_hypothesis: bool
    reason_support_type: str | None
    evidence_ids: list[str]
    status_before: str | None
    status_after: str | None
    temporal_note: str
    limitations: list[str]


class N5Contradiction(StrictModel):
    contradiction_key: str
    claim_a_event_key: str
    claim_b_event_key: str
    evidence_ids: list[str]
    incompatibility: str
    possible_context_difference: str
    resolution_status: Literal["unresolved", "resolved_by_evidence"]
    needed_evidence: list[str]


class N5Unresolved(StrictModel):
    question: str
    related_event_keys: list[str]
    evidence_ids: list[str]
    needed_evidence: list[str]


class N5Response(StrictModel):
    changes: list[N5Change]
    unchanged_event_keys: list[str]
    contradictions: list[N5Contradiction]
    unresolved_questions: list[N5Unresolved]
    project_summary_update: str


class MatchDimensions(StrictModel):
    same_question: bool | None
    same_mechanism: bool | None
    same_evidence: bool | None
    same_history: bool | None
    same_scope: bool | None


class N6Proposal(StrictModel):
    proposal_key: str
    title: str
    subject_description: str
    subject_focus: str
    central_question: str
    scope_includes: list[str]
    scope_excludes: list[str]
    origin_event_keys: list[str]
    history_change_keys: list[str]
    evidence_ids: list[str]
    signals_satisfied: list[str]
    related_existing_topic_ids: list[int]
    usefulness_or_interest_basis: str
    limitations_to_scope: list[str]


class N6Decision(StrictModel):
    proposal_key: str
    decision: Literal["CREATE_TOPIC", "APPEND_REVISION", "NO_OP", "UNCERTAIN"]
    topic_id: int | None
    reason: str
    matched_existing_topic_ids: list[int]
    match_basis: str
    match_dimensions: MatchDimensions
    supporting_evidence_ids: list[str]
    uncertainty_note: str


class N6Rejected(StrictModel):
    candidate_description: str
    event_keys: list[str]
    evidence_ids: list[str]
    reason: str
    retained_upstream_as_evidence: bool


class N6Response(StrictModel):
    topic_proposals: list[N6Proposal]
    topic_decisions: list[N6Decision]
    rejected_candidates: list[N6Rejected]
    no_topic_reason: str


class NarrativeUnit(StrictModel):
    text: str
    evidence_ids: list[str]
    epistemic_mode: Literal["established", "reported", "hypothesized", "unresolved"]
    stage_scope: str | None


class NarrativeBlock(StrictModel):
    block_kind: Literal[
        "paragraph", "bullets", "steps", "equation", "code_reference", "artifact_reference", "table"
    ]
    units: list[NarrativeUnit]
    artifact_source_ids: list[str] = Field(default_factory=list)


class NarrativeSection(StrictModel):
    section_key: str
    heading: str
    purpose: str
    blocks: list[NarrativeBlock]


class ComponentStatus(StrictModel):
    component: str
    status: Literal["proposed", "researched", "prototyped", "implemented", "tested", "validated"]
    evidence_ids: list[str]
    scope_note: str


class OmittedSection(StrictModel):
    suggested_heading: str
    absent_reason: str
    needed_evidence: list[str]


class TechnicalDecision(StrictModel):
    decision: str
    alternatives: list[str]
    reason: str
    stage: str
    evidence_ids: list[str]


class DevelopmentMilestone(StrictModel):
    temporal_label: str
    development: str
    change_key: str
    evidence_ids: list[str]


class Limitation(StrictModel):
    description: str
    evidence_ids: list[str]
    impact: str


class OpenQuestion(StrictModel):
    question: str
    evidence_ids: list[str]
    needed_evidence: list[str]


class N7Narrative(StrictModel):
    proposal_key: str
    existing_topic_id: int | None
    title: str
    subject_focus: str
    central_question: str
    status: Literal["proposed", "researched", "prototyped", "implemented", "tested", "validated"]
    status_scope: str
    component_statuses: list[ComponentStatus]
    overview: str
    overview_units: list[NarrativeUnit]
    sections: list[NarrativeSection]
    omitted_sections: list[OmittedSection]
    technical_decisions: list[TechnicalDecision]
    development_milestones: list[DevelopmentMilestone]
    limitations: list[Limitation]
    open_questions: list[OpenQuestion]
    related_topic_ids: list[int]
    all_evidence_ids: list[str]


class N7Unresolved(StrictModel):
    question: str
    proposal_key: str
    evidence_ids: list[str]
    needed_evidence: list[str]


class N7Response(StrictModel):
    narratives: list[N7Narrative]
    updated_project_summary: str
    unresolved_questions: list[N7Unresolved]


class RepairSummary(StrictModel):
    issue_type: str
    resolution: str


class N7RepairResponse(N7Response):
    repair_summary: list[RepairSummary]


class N8Issue(StrictModel):
    type: str
    severity: Literal["critical", "major", "minor"]
    affected_text: str
    evidence_ids: list[str]
    required_correction: str


class N8Result(StrictModel):
    proposal_key: str
    decision: Literal["APPROVE", "REVISE", "HOLD"]
    issues: list[N8Issue]
    evidence_assessment: str
    completeness_assessment: str
    coherence_assessment: str
    repetition_assessment: str
    uncertainty_assessment: str
    reason: str


class N8Response(StrictModel):
    validation_results: list[N8Result]
    summary: str


class TopicRecord(StrictModel):
    schema_version: Literal["2.1"]
    record_kind: Literal["pkb_narrative_topic"]
    project_id: str
    topic_id: int
    current_revision_id: str
    title: str
    subject_focus: str
    central_question: str
    scope_includes: list[str]
    scope_excludes: list[str]
    related_topic_ids: list[int]
    created_at: str
    last_revised_at: str
    privacy: Literal["internal", "restricted", "unknown"]
    status: str
    status_scope: str
    component_statuses: list[dict]
    current_narrative: dict
    evidence_ids: list[str]
    source_version_ids: list[str]
    history_change_keys: list[str]
    revisions: list[dict]
    render: dict


NODE_MODELS = {
    "N2": N2Response,
    "N4": N4Response,
    "N5": N5Response,
    "N6": N6Response,
    "N7": N7Response,
    "N7R": N7RepairResponse,
    "N8": N8Response,
}


def parse_node(node_id: str, payload: dict):
    model = NODE_MODELS[node_id]
    return model.model_validate(payload)
