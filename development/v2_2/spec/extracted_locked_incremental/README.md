# PKB_Narrative v2.2 — Iterative evidence/knowledge contracts

This is the proposed locked design for N4 → N5 → N5b in the file-by-file project backfill. It extends the final converged v2.1 prompt library and does NOT replace N6–N9 or the final topic JSON/Markdown output.

## Copy-ready prompts

- `n4_extract_one_source_v2_2.md`: one target source version → quote-validated claims and passage coverage.
- `n5_document_report_and_history_v2_2.md`: one source's validated evidence + historical context → individual document report and history comparison.
- `n5b_accumulate_project_context_v2_2.md`: validated one-document report + relevant current items → JSON patch operations.

## Machine-readable JSON Schema (Draft 2020-12)

- `n4_evidence_response_v2_2.schema.json`: N4 model response.
- `n5_document_report_response_v2_2.schema.json`: N5 model response with `document_report` semantic content.
- `document_report_v2_2.schema.json`: persisted file-level report including Python-owned metadata.
- `project_context_v2_2.schema.json`: accumulated project context persisted by Python.
- `n5b_accumulation_patch_v2_2.schema.json`: N5b proposed patches.

The schema validators check shape and enums only. Python must additionally verify **real** source IDs, evidence IDs, quote authenticity, source version consistency, allowed source permissions, privacy, history references, idempotency, and stage correctness. Illustrative placeholder strings in the examples are not valid factual data.

`n5b_accumulation_patch_v2_2.schema.json` uses a `oneOf` operation union. The runtime patch applicator must enforce operation-specific semantic preconditions and block unsupported evidence/status rewriting.

## Operational note

Run N3/N4/N5/N5b once per queued source version. Persist source report, accepted evidence and working-context patch with a commit journal; advance queue only after successful durable completion. N6–N9 run after required source queue completion. Preserve immutable source histories and final topic revision histories. The final topic format remains v2.1.

Read the accompanying master document `PKB_Narrative_v2_N4_N5_N5b_Design_Lock.md` for original research mappings, owner boundaries, migration guidance, example contracts and acceptance fixtures.
