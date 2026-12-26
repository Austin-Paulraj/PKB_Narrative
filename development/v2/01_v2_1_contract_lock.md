# v2.1 contract lock

Authority, in order:

1. Topic-only policy: topics are useful or interesting internal project knowledge only.
2. Final converged prompt library and the eight extracted prompt files.
3. Readiness file and December 18 redesign plan only where they do not conflict with 1–2.

## Schema

- `schema_version`: `2.1`
- Store: JSON/JSONL, not SQLite
- Topic IDs and revision IDs: allocated only by Python
- Publication fields forbidden: `publication_value`, `linkedin_potential`, `github_potential`, `publication_intentions`

## Prompt hashes (installed files)

| File | SHA-256 |
|---|---|
| `prompts/shared_context_v2.md` | `79cad4d400ddcd260286d78dfea29bb6561f7a621aeae61a2af8680274e87def` |
| `prompts/reference_triage_v2.md` | `3f94ae2de47102ee5a39f2306301899a5ef12bd11e0d2c7db7460f5a512196d9` |
| `prompts/extract_evidence_v2.md` | `de3a52180a3f2b5e2f4f4c28432cbe3ddb0246f48f9693a512b59f9341e463b5` |
| `prompts/compare_history_v2.md` | `ccf6eb042d15e3531cd4eb088585cdfc3582c0283b30d7c813fa95b2c18c39bc` |
| `prompts/curate_topics_v2.md` | `2e69ba2a2a1dfad2c3d3379f5dea230f275cb5647cbeecfa91bf850d61e426f3` |
| `prompts/synthesize_narrative_v2.md` | `8c3da48330777d1d0733c1a4035545e321c4ba9d42082a4d8990eefe06015183` |
| `prompts/revise_narrative_v2.md` | `97f050beeaadb86064efc6ec51e2f87620d887d49351c2e7d6cf442a1b6fe739` |
| `prompts/validate_narrative_v2.md` | `5c1575d96678a375e3dcf98e7f9e0832f5f80a04aa8baaea3faa7a4d6075e545` |

v1 prompts `extract_v1.md` and `match_v1.md` remain on disk and are not loaded by the v2 runtime.

## Recovery

JSON journal/replay. See `04_recovery_commit_protocol.md`.
