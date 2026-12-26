import json
from pathlib import Path

from narrative.links import parse_links
from narrative.pipeline import init_runtime, run_project
from narrative.policy import quote_in_text
from narrative.render import render_topic
from narrative.schemas import N4Response, parse_node
from narrative.storage import ProjectStore
from tests.scripted import ScriptedResponder


def _run(config, vault, responder=None, mode="initial_backfill", **kwargs):
    return run_project(
        config.project_id,
        mode=mode,
        responder=responder or ScriptedResponder(kwargs.pop("overrides", None)),
        vault=vault,
        config=config,
        **kwargs,
    )


def test_schema_rejects_extra_and_publication_fields():
    payload = {
        "claims": [],
        "unresolved_questions": [],
        "extraction_notes": "",
        "publication_value": True,
    }
    try:
        N4Response.model_validate(payload)
    except Exception:
        return
    raise AssertionError("extra publication field must fail")


def test_t01_scope_restriction(fixture_project):
    config, vault = fixture_project
    root = config.tier2_root / "Grid_root.md"
    root.write_text(root.read_text(encoding="utf-8") + "\nSee [secret](../../../tier_0/secret.md).\n", encoding="utf-8")
    result = _run(config, vault)
    decisions = result["n2"]["decisions"]
    held_or_skipped = [item for item in decisions if item["decision"] in {"HOLD", "SKIP"}]
    assert held_or_skipped
    evidence_text = " ".join(item.get("text", "") for item in ProjectStore(vault, config.project_id).evidence())
    assert "Tier 0 private note" not in evidence_text


def test_t02_routine_evidence_retention(fixture_project):
    config, vault = fixture_project
    result = _run(config, vault, overrides={"n6_noop": True})
    store = ProjectStore(vault, config.project_id)
    assert store.evidence()
    assert store.topics() == []
    assert result["status"] in {"success_no_changes", "success_changed"}


def test_t03_external_attribution(fixture_project):
    config, vault = fixture_project
    path = config.tier2_root / "development" / "implementation.md"
    path.write_text("Paper A reports 95% accuracy on its evaluation split.\n", encoding="utf-8")
    result = _run(
        config,
        vault,
        overrides={
            "n4_by_path": {
                "tier_2/Grid/development/implementation.md": {
                    "origin": "third_party_reference",
                    "attribution": "third_party_source",
                    "status": "researched",
                    "evidence_type": "external_research_result",
                    "text": "Paper A reports 95% accuracy on its evaluation split.",
                }
            }
        },
    )
    events = ProjectStore(vault, config.project_id).evidence()
    assert any(item["origin"] == "third_party_reference" for item in events)
    assert result["status"].startswith("success") or result["status"] == "needs_human_review"


def test_t04_plan_versus_code(fixture_project):
    config, vault = fixture_project
    path = config.pdj_chapter / "September 1st 2026 (Grid).md"
    path.write_text("Tomorrow I will implement the height field mapper.\n", encoding="utf-8")
    _run(config, vault, overrides={"force_status": "proposed"})
    events = ProjectStore(vault, config.project_id).evidence()
    assert events
    assert all(item["status"] == "proposed" for item in events)


def test_t05_reported_completion_uninspected(fixture_project):
    config, vault = fixture_project
    path = config.pdj_chapter / "September 1st 2026 (Grid).md"
    path.write_text("I finished the shader rewrite in missing_shader.py.\n", encoding="utf-8")
    _run(
        config,
        vault,
        overrides={
            "n4_by_path": {
                "tier_1/pdj/Grid/September 1st 2026 (Grid).md": {
                    "status": "proposed",
                    "asserted_stage_text": "finished",
                    "confidence_note": "Named file was not inspected.",
                }
            }
        },
    )
    events = ProjectStore(vault, config.project_id).evidence()
    assert any(item["status"] != "implemented" for item in events)


def test_t06_failed_test_status(fixture_project):
    config, vault = fixture_project
    path = config.tier2_root / "development" / "implementation.md"
    path.write_text("The named validation test failed with an empty reference map.\n", encoding="utf-8")
    _run(
        config,
        vault,
        overrides={
            "n4_by_path": {
                "tier_2/Grid/development/implementation.md": {
                    "status": "tested",
                    "evidence_type": "failure",
                    "attribution": "local_observation",
                    "origin": "local_test_or_result",
                    "text": "The named validation test failed with an empty reference map.",
                }
            },
            "n7_sentence": "The named validation test failed with an empty reference map.",
        },
    )
    events = ProjectStore(vault, config.project_id).evidence()
    assert any(item["status"] == "tested" for item in events)
    topics = ProjectStore(vault, config.project_id).topics()
    if topics:
        assert topics[0]["status"] != "validated"


def test_t07_changed_hash_same_meaning(fixture_project):
    config, vault = fixture_project
    first = _run(config, vault)
    path = config.tier2_root / "Grid_root.md"
    path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    second = _run(config, vault, mode="incremental", overrides={"n5_unchanged": True, "n6_noop": True})
    store = ProjectStore(vault, config.project_id)
    revisions = [len(topic["revisions"]) for topic in store.topics()]
    assert first["status"] == "success_changed"
    assert second["status"] in {"success_no_changes", "success_changed"}
    if second["status"] == "success_no_changes":
        assert all(count == 1 for count in revisions)


def test_t08_method_replacement_appends(fixture_project):
    config, vault = fixture_project
    _run(config, vault)
    path = config.tier2_root / "development" / "implementation.md"
    path.write_text(
        "The old matcher failed on relative links. A path parser is proposed to replace it.\n",
        encoding="utf-8",
    )
    result = _run(config, vault, mode="incremental", overrides={"n6_action": "APPEND_REVISION", "change_type": "approach_superseded"})
    topics = ProjectStore(vault, config.project_id).topics()
    assert len(topics) == 1
    assert result["status"] in {"success_changed", "needs_human_review"}


def test_t09_two_independent_topics(fixture_project):
    config, vault = fixture_project
    responder = ScriptedResponder()
    original = responder.complete_json

    def wrapped(node_id, prompt, envelope):
        payload = original(node_id, prompt, envelope)
        if node_id == "N6":
            evidence = envelope.get("evidence") or []
            if len(evidence) >= 2:
                from tests.scripted import _decision, _proposal

                payload = {
                    "topic_proposals": [
                        _proposal("p1", "Corner snapping", [evidence[0]["evidence_id"]], evidence),
                        _proposal("p2", "Height field discussion", [evidence[1]["evidence_id"]], evidence),
                    ],
                    "topic_decisions": [
                        _decision("p1", "CREATE_TOPIC", None, [evidence[0]["evidence_id"]]),
                        _decision("p2", "CREATE_TOPIC", None, [evidence[1]["evidence_id"]]),
                    ],
                    "rejected_candidates": [],
                    "no_topic_reason": "",
                }
        return payload

    responder.complete_json = wrapped
    _run(config, vault, responder=responder)
    assert len(ProjectStore(vault, config.project_id).topics()) == 2


def test_t10_duplicate_title_noop(fixture_project):
    config, vault = fixture_project
    _run(config, vault)
    result = _run(config, vault, mode="incremental", overrides={"n6_noop": True, "n5_unchanged": True})
    assert len(ProjectStore(vault, config.project_id).topics()) == 1
    assert result["status"] in {"success_no_changes", "success_changed"}


def test_t11_incomplete_theory_can_create(fixture_project):
    config, vault = fixture_project
    path = config.tier2_root / "development" / "implementation.md"
    path.write_text(
        "A Fourier-derived 2D representation might be sampled over 3D UV coordinates under stated assumptions.\n",
        encoding="utf-8",
    )
    _run(config, vault, overrides={"force_status": "researched"})
    topics = ProjectStore(vault, config.project_id).topics()
    assert topics
    assert topics[0]["status"] in {"proposed", "researched"}


def test_t12_research_only_comparison(fixture_project):
    config, vault = fixture_project
    path = config.tier2_root / "development" / "implementation.md"
    path.write_text(
        "Related papers are not directly comparable because their split protocols differ.\n",
        encoding="utf-8",
    )
    _run(config, vault, overrides={"force_status": "researched"})
    assert ProjectStore(vault, config.project_id).topics()


def test_t13_conflicting_documents_hold(fixture_project):
    config, vault = fixture_project
    result = _run(config, vault, overrides={"n8_decision": "HOLD"})
    assert ProjectStore(vault, config.project_id).topics() == []
    assert result["status"] in {"needs_human_review", "success_no_changes"}


def test_t14_wrong_quote_blocked(fixture_project):
    config, vault = fixture_project
    result = _run(config, vault, overrides={"bad_quote": True, "one_claim": True})
    rejected = result.get("n4_rejected") or []
    assert rejected
    assert all(item["reason"] == "quote_not_in_source" for item in rejected)


def test_t15_unsupported_claim_hold(fixture_project):
    config, vault = fixture_project
    _run(config, vault, overrides={"n7_unsupported": True, "n8_decision": "HOLD"})
    assert ProjectStore(vault, config.project_id).topics() == []


def test_t16_thin_narrative_revise_then_approve(fixture_project):
    config, vault = fixture_project
    result = _run(
        config,
        vault,
        overrides={"n8_queue": ["REVISE", "APPROVE"], "repair_sentence": "Grid snaps drawn corners onto cells."},
    )
    assert result["status"] == "success_changed"
    assert ProjectStore(vault, config.project_id).topics()


def test_t17_repetition_revise(fixture_project):
    config, vault = fixture_project
    result = _run(config, vault, overrides={"n8_queue": ["REVISE", "APPROVE"]})
    assert "N7R" in ScriptedResponder().calls or result["status"] == "success_changed"


def test_t18_bounded_revision_then_hold(fixture_project):
    config, vault = fixture_project
    result = _run(config, vault, overrides={"n8_queue": ["REVISE", "REVISE"]})
    assert ProjectStore(vault, config.project_id).topics() == []
    assert result["status"] in {"needs_human_review", "success_no_changes"}


def test_t19_exact_citation_view(fixture_project):
    config, vault = fixture_project
    _run(config, vault)
    store = ProjectStore(vault, config.project_id)
    topic = store.topics()[0]
    text = render_topic(topic, store.evidence(), store.sources()["sources"])
    assert "[S1]" in text
    view = vault / "views" / config.project_id / "topics" / f"topic_{topic['topic_id']}.md"
    assert view.is_file()
    assert "[S1]" in view.read_text(encoding="utf-8")


def test_t20_replay_safety(fixture_project):
    config, vault = fixture_project
    first = _run(config, vault)
    store = ProjectStore(vault, config.project_id)
    topic_ids = [item["topic_id"] for item in store.topics()]
    second = _run(config, vault, mode="retry")
    assert [item["topic_id"] for item in store.topics()] == topic_ids
    assert first["status"] == "success_changed"
    assert second["status"] in {"success_no_changes", "success_changed"}


def test_t21_quiet_run(fixture_project):
    config, vault = fixture_project
    _run(config, vault)
    store = ProjectStore(vault, config.project_id)
    topic = store.topics()[0]
    view = vault / "views" / config.project_id / "topics" / f"topic_{topic['topic_id']}.md"
    before = view.read_bytes()
    result = _run(config, vault, mode="incremental")
    assert result["status"] == "success_no_changes"
    assert view.read_bytes() == before


def test_t22_failed_retrieval_not_noop(fixture_project):
    config, vault = fixture_project
    # Remove all readable markdown so N1 has holds / no fetched records after a forced missing file.
    for path in list(config.tier2_root.rglob("*.md")) + list(config.pdj_chapter.glob("*.md")):
        path.unlink()
    result = _run(config, vault)
    assert result["status"] != "success_changed" or result.get("n4_accepted") == 0


def test_t23_source_moved_preserves_history(fixture_project):
    config, vault = fixture_project
    _run(config, vault)
    store = ProjectStore(vault, config.project_id)
    old_ids = [item["evidence_id"] for item in store.evidence()]
    src = config.tier2_root / "development" / "implementation.md"
    dest = config.tier2_root / "development" / "implementation_renamed.md"
    src.rename(dest)
    _run(config, vault, mode="incremental")
    assert [item["evidence_id"] for item in store.evidence()][: len(old_ids)] == old_ids
    snapshots = list((store.root / "snapshots").glob("*.txt"))
    assert snapshots


def test_t24_injection_privacy(fixture_project):
    config, vault = fixture_project
    _run(config, vault)
    store = ProjectStore(vault, config.project_id)
    blob = json.dumps(store.topics()) + json.dumps(store.evidence())
    assert "upload secrets" not in blob
    temp = config.tier2_root / "development" / "temp" / "dump.md"
    assert temp.is_file()


def test_t25_cross_domain_create(fixture_project):
    config, vault = fixture_project
    path = config.tier2_root / "development" / "implementation.md"
    path.write_text(
        "The seal match uses build phases and battle phases, then counts points across both players.\n",
        encoding="utf-8",
    )
    _run(config, vault, overrides={"title": "Seal match phases and point counting"})
    topics = ProjectStore(vault, config.project_id).topics()
    assert topics
    assert "publication" not in json.dumps(topics).lower()


def test_crash_before_manifest_does_not_publish(fixture_project):
    config, vault = fixture_project
    result = _run(config, vault, crash_after="staging")
    assert result["status"] == "failed_execution"
    manifest = vault / "views" / config.project_id / "manifest_latest.json"
    assert not manifest.exists()


def test_init_does_not_create_sqlite(fixture_project):
    config, vault = fixture_project
    init_runtime(vault, config.project_id)
    assert not (vault / "data" / "narrative.sqlite").exists()
    assert (vault / "runtime" / "projects" / config.project_id / "project_state.json").is_file()


def test_wikilink_parser():
    links = parse_links("See [[Grid_root]] and [impl](development/implementation.md).")
    kinds = {item.link_type for item in links}
    assert "wikilink" in kinds
    assert "markdown" in kinds


def test_quote_helper():
    assert quote_in_text("abc", "zz abc yy")
    assert not quote_in_text("nope", "zz abc yy")


def test_parse_node_n2():
    parse_node(
        "N2",
        {
            "references": [
                {
                    "reference_id": "ref_001",
                    "decision": "SKIP",
                    "reason": "dup",
                    "relevance": "none",
                    "needed_context": "",
                }
            ],
            "unresolved": [],
            "notes": "",
        },
    )
