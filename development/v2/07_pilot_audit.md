# Step 7 — audit

## What was reviewed

- Synthetic fixture topics from T01–T25
- Inspect coverage for the three named projects
- Live-run blockage
- Privacy and gitignore controls
- Runtime reliability of the JSON store, renderer, and crash path

## Findings

1. **Live topic usefulness cannot be scored.** No live N2–N8 outputs exist. The owning blocker is adapter authentication, not N6 topic selection.
2. **Synthetic pipeline behavior matched the contract tests.** Citation rendering, HOLD, bounded repair, no-op rerun, quote rejection, and crash-before-manifest all passed.
3. **Seal PDF is held, not invented.** Inspect recorded `unsupported_format` for `init_source_plan.pdf`.
4. **LinkedIn research dumps stayed out of scope.** Inspect listed 8 files and excluded `development/temp/`.
5. **PKB_Narrative scan stayed on vault docs.** Runtime, data, and views were not inspect inputs.
6. **Privacy.** Live runs wrote nothing. `.gitignore` now covers `runtime/`, `data/`, `views/`, and `config/projects.local.json`.
7. **History.** Synthetic rename/move kept prior evidence IDs and snapshots.

## Limitations

- Cursor CLI is present but not authenticated in this environment.
- PDF extraction is not implemented.
- LangGraph durable pause/resume is not claimed.
- No scheduler, full-PKB scan, or publication automation was added.
- Human review of live topic quality is deferred until a proven adapter can run the three projects.

## Stop line

Stopped before scheduler, full-PKB scan, and publication automation.
