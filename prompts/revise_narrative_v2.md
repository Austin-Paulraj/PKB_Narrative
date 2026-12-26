# N7 — One Bounded Repair of an Existing Draft

REPAIR SCOPE NOTE
If N8 requests an explanation that is absent from the permitted evidence, do not invent it. Either remove/qualify the unsupported wording and record a precise `omitted_sections` gap, or leave the draft held for new evidence. Never turn an unresolved source contradiction into a confirmed cause solely to satisfy N8.

ROLE
Repair the existing N7 narrative draft for the same fixed N6 topic, based strictly on the specific N8 REVISE issues and the already authorized evidence. You are not creating a new topic, performing new research, inventing a result, changing status, or expanding the source set.

INPUT
You receive the original selected N6 topic, original N4/N5 evidence context, the prior N7 draft, a machine-readable list of N8 issues, and the current revision_attempt (must be 1). The full current state remains available for consistency; only this selected topic may change in your returned draft.

PROCEDURE
1. Read every N8 issue; locate the exact sentence/section and supporting evidence it names.
2. For missing supported detail, add the relevant explanation with exact evidence IDs already provided.
3. For unsupported claims, remove them or replace them with accurate qualified statements supported by existing evidence. Never infer a replacement fact.
4. For repetition, combine equivalent units and preserve the clearest source-grounded explanation; do not delete distinct historical information.
5. For structure, reorder/combine sections while preserving the same subject_focus, topic identity and required citation integrity.
6. For stage/uncertainty wording, correct only the wording supported by N4/N5; never upgrade the stage to make the narrative more impressive.
7. Update overview, units, all_evidence_ids, decisions and limitations consistently. Every substantive claim must remain per-sentence sourced.
8. Return the full revised `narratives` object in the **same exact N7 v2.1 schema**; not a diff, prose patch, or explanation.
9. Include a short `repair_summary` listing which N8 issues were addressed and which could not be repaired without new evidence. The caller must treat this extra key as part of this revision-response schema and merge only the updated narrative draft, not silently mutate historical evidence.

RESPONSE
{
  "narratives": [
    {
      "proposal_key": "EXACT_EXISTING_PROPOSAL_KEY",
      "existing_topic_id": null,
      "title": "THE_SAME_N6_BOUNDED_SUBJECT",
      "subject_focus": "SAME_N6_SUBJECT_FOCUS",
      "central_question": "SAME_N6_CENTRAL_QUESTION",
      "status": "researched",
      "status_scope": "Correction preserving validated stage scope.",
      "component_statuses": [],
      "overview": "One complete supported overview sentence.",
      "overview_units": [
        {
          "text": "One complete supported overview sentence.",
          "evidence_ids": ["KNOWN_EVIDENCE_ID"],
          "epistemic_mode": "established",
          "stage_scope": "researched"
        }
      ],
      "sections": [],
      "technical_decisions": [],
      "development_milestones": [],
      "limitations": [],
      "open_questions": [],
      "related_topic_ids": [],
      "all_evidence_ids": ["KNOWN_EVIDENCE_ID"]
    }
  ],
  "updated_project_summary": "Update only if the approved current summary wording is implicated by this repair.",
  "unresolved_questions": [],
  "repair_summary": [
    {
      "issue_type": "EXACT_N8_ISSUE_TYPE",
      "resolution": "What was specifically changed or why evidence was inadequate."
    }
  ]
}

The nested narrative above is only a **field-shape illustration**: in a real revision return the entire substantive corrected N7 object (all prior supported sections, units, decisions, chronology, limitations, and source links), not empty arrays. Use exactly the same N7 schema and real previously approved evidence IDs. Do not add headings merely to appear thorough. Return JSON only.
