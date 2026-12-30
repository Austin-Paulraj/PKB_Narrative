import json
from pathlib import Path

from narrative.nodes import normalize_n5_response, normalize_n5b_patch
from narrative.pipeline import run_project
from narrative.storage import ProjectStore
from shared.json_schema import SchemaFailure, validate_instance
from tests.scripted import ScriptedResponder

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "v2_2"
SCHEMAS = [
    "n4_evidence_response_v2_2",
    "n5_document_report_response_v2_2",
    "document_report_v2_2",
    "n5b_accumulation_patch_v2_2",
    "project_context_v2_2",
]


def test_shipped_examples_validate():
    vault = Path(__file__).resolve().parents[1]
    for name in SCHEMAS:
        payload = json.loads((FIXTURES / f"{name}.example.json").read_text(encoding="utf-8"))
        validate_instance(name, payload, vault)


def test_schema_rejects_extra_property():
    vault = Path(__file__).resolve().parents[1]
    payload = json.loads((FIXTURES / "n4_evidence_response_v2_2.example.json").read_text(encoding="utf-8"))
    payload["publication_value"] = True
    try:
        validate_instance("n4_evidence_response_v2_2", payload, vault)
    except SchemaFailure:
        return
    raise AssertionError("extra field must fail")


def test_file_loop_invokes_n4_n5_n5b_per_source(fixture_project):
    config, vault = fixture_project
    responder = ScriptedResponder()
    result = run_project(config.project_id, mode="initial_backfill", responder=responder, vault=vault, config=config)
    n4_calls = responder.calls.count("N4")
    n5_calls = responder.calls.count("N5")
    n5b_calls = responder.calls.count("N5b")
    assert n4_calls >= 2
    assert n4_calls == n5_calls == n5b_calls
    assert result["status"] in {"success_changed", "success_no_changes", "needs_human_review"}
    store = ProjectStore(vault, config.project_id)
    assert store.list_reports()
    assert store.project_context().get("knowledge_items") is not None


def test_link_items_requires_relationship_type():
    vault = Path(__file__).resolve().parents[1]
    payload = {
        "source_version_id": "SRC-017_9c72b1ab648cbac3",
        "operations": [
            {
                "operation": "LINK_ITEMS",
                "target_item_id": "KI-003",
                "related_item_ids": ["KI-004"],
                "evidence_ids": ["EV-017"],
            }
        ],
        "overview_patch": {"replace_summary": None, "supporting_evidence_ids": [], "reason": ""},
        "unresolved_integration_questions": [],
        "consumed_document_group_keys": [],
        "coverage_note": "fixture",
    }
    try:
        validate_instance("n5b_accumulation_patch_v2_2", payload, vault)
    except SchemaFailure:
        return
    raise AssertionError("LINK_ITEMS without relationship_type must fail")


def test_p2_t01_allowed_wikilink_followed(fixture_project):
    config, vault = fixture_project
    result = run_project(config.project_id, mode="initial_backfill", responder=ScriptedResponder(), vault=vault, config=config)
    assert any(item["decision"] == "FOLLOW" for item in result["n2"]["decisions"])


def test_p2_t18_missing_relationship_type_rejected():
    test_link_items_requires_relationship_type()


def test_p2_t19_unknown_item_rejected(fixture_project):
    config, vault = fixture_project
    result = run_project(
        config.project_id,
        mode="initial_backfill",
        responder=ScriptedResponder({"n5b_bad_link": True}),
        vault=vault,
        config=config,
    )
    assert result["status"] == "failed_execution"


def test_crash_after_file_commit_keeps_prior_progress(fixture_project):
    config, vault = fixture_project
    result = run_project(
        config.project_id,
        mode="initial_backfill",
        responder=ScriptedResponder(),
        vault=vault,
        config=config,
        crash_after="file_commit",
    )
    assert result["status"] == "failed_execution"
    store = ProjectStore(vault, config.project_id)
    assert store.list_reports()


def test_n5_history_questions_are_normalized_to_strings():
    vault = Path(__file__).resolve().parents[1]
    payload = json.loads((FIXTURES / "n5_document_report_response_v2_2.example.json").read_text(encoding="utf-8"))
    payload["document_report"]["history_analysis"]["unresolved_questions"] = [
        {"question": "What caused the stale read?", "related_event_keys": [], "evidence_ids": [], "needed_evidence": []}
    ]
    normalized = normalize_n5_response(payload)
    validate_instance("n5_document_report_response_v2_2", normalized, vault)
    assert normalized["document_report"]["history_analysis"]["unresolved_questions"] == ["What caused the stale read?"]


def test_n5b_unknown_detail_keys_are_normalized():
    vault = Path(__file__).resolve().parents[1]
    payload = {
        "source_version_id": "SRC-017_9c72b1ab648cbac3",
        "operations": [
            {
                "operation": "ADD_ITEM",
                "provisional_item_key": "NEW_1",
                "facet": "project_context",
                "subject_key": "fixture",
                "statement": "A fixture statement.",
                "detail_patch": {
                    "question_and_motivation": ["Keep the original motive."],
                    "limitations": ["Still proposed."],
                },
                "evidence_ids": ["EV-017"],
            }
        ],
        "overview_patch": {"replace_summary": None, "supporting_evidence_ids": [], "reason": ""},
        "unresolved_integration_questions": [],
        "consumed_document_group_keys": [],
        "coverage_note": "fixture",
    }
    normalized = normalize_n5b_patch(payload)
    validate_instance("n5b_accumulation_patch_v2_2", normalized, vault)
    detail = normalized["operations"][0]["detail_patch"]
    assert "Keep the original motive." in detail["motivation_and_constraints"]
    assert "Still proposed." in detail["limitations_and_unknowns"]


def test_noop_n5b_still_completes_file(fixture_project):
    config, vault = fixture_project
    run_project(config.project_id, mode="initial_backfill", responder=ScriptedResponder(), vault=vault, config=config)
    path = config.tier2_root / "Grid_root.md"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    result = run_project(
        config.project_id,
        mode="incremental",
        responder=ScriptedResponder({"n5_unchanged": True, "n5b_noop": True, "n6_noop": True}),
        vault=vault,
        config=config,
    )
    assert result["status"] in {"success_no_changes", "success_changed"}
    store = ProjectStore(vault, config.project_id)
    assert store.list_reports()
