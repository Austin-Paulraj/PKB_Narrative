# PKB_Narrative v2.2 implementation status

## Implemented

- Preflight inventory and v2.2 spec copy under `development/v2_2/`
- Adapter uses environment variable name `CURSOR_API_KEY` only; stdin prompts; launcher skip of `pending-launchers`; timeout from runtime config; typed auth/timeout errors; secret redaction
- Per-project lock with process identity and stale recovery
- v2.2 N4/N5/N5b prompts, five schemas, five examples
- File-by-file LangGraph loop, document reports, working project context, v2.1 topic JSON and Markdown
- CLI: `status`, `resume`, existing inspect/prove-adapter/backfill/refresh

## Verification performed

- `python -m pytest -q` → 65 passed
- `python -m narrative prove-adapter` → `proven: true`, `api_key_env: CURSOR_API_KEY`
- LinkedIn backfill `run_578f9c0e41aa` → `success_changed`, 8 topics
- Unchanged refresh `run_7de1f23173ce` → `success_no_changes`, 0 model calls

## Data created locally

- `runtime/projects/LinkedIn-AutoPosting/` evidence, reports, context, topics
- `views/LinkedIn-AutoPosting/`
- Diagnostic copy of the incomplete earlier runtime under `runtime/diagnostics/`

## Open defects / held sources

- N2 held ambiguous wikilink `Project Dev Journal`
- Live model JSON sometimes needed schema normalization
- File-hash vs text-hash mismatch remains a possible future cleanup

## Intentional deviations

- N5b/N5 live outputs are normalized onto shipped schemas instead of weakening those schemas
- Accepted evidence is persisted at each file commit so later files can cite earlier IDs
- Incomplete earlier LinkedIn runtime was copied, not deleted, after a recursive-delete command was blocked

## What has NOT been done

- PKB_Narrative live backfill
- Seal_Game_Dev live backfill
- Live mutation of original LinkedIn/PDJ sources
- GitHub push, PR, or `main` replacement
- Git commit
