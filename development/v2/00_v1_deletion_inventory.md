# Step 0 — v1 deletion inventory

Generated from the live tree before purge. Machine-readable inventory: `development/v2/00_v1_deletion_inventory.json`.

Git status before delete: branch `main`, ahead of `origin/main` by 1 commit. Untracked: `views.rar` plus this Step 0 work (`scripts/`, `tests/test_purge.py`, `development/v2/`). No unexpected uncommitted user source edits.

## DELETE

| Path | Type | Producer | Purpose | Recoverability |
|---|---|---|---|---|
| `data/narrative.sqlite` | file | v1 store | SQLite narrative database | archive then delete |
| `views/` generated topics, CSV, manifest | dir/files | v1 renderer | generated views | archive then delete |
| `views.rar` | file | manual archive of views | obsolete generated bundle | archive then delete |
| `development/audit.md` | file | v1 CLI | v1 audit counts | archive then delete |
| `development/backfill_progress.txt` | file | v1 backfill | v1 progress log | archive then delete |
| `__pycache__/`, `*.pyc`, `.pytest_cache/` | cache | Python/pytest | generated caches | regenerable |

No sqlite sidecar files or v1 run locks were present.

## PRESERVE

Python source, tests, fixtures, prompts, `Agent.md`, `PKB_Narrative_root.md`, development guides, `.obsidian`, `Narrative_Inspect.ipynb`, `requirements.txt`, `.gitignore`, and original PKB/PDJ sources outside this repo.

## REVIEW — not auto-deleted

| Path | Reason |
|---|---|
| `config/sources.json` | v1 multi-project scan config; replaced later by v2 project config, not a generated view |
| `development/adapter_proof.json` | historical v1 adapter record |
| `development/daily_refresh.md` | schedule note; task is not registered |

## Acceptance tests

`python -m pytest tests/test_purge.py -q` → 6 passed.
