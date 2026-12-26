# Recovery and commit protocol

Authoritative narrative store is JSON/JSONL under `runtime/projects/<project_id>/`. SQLite is not used.

## Choice

JSON journal/replay, not a second SQLite database. LangGraph is compiled without a durable checkpointer. A saved `project_state.json` is not a LangGraph step checkpoint. Process-kill resume of an in-flight graph is not claimed. Restart recovery is:

1. Incomplete `runtime/runs/<run_id>/staging` without `commit_manifest.json` is deleted.
2. `manifest_latest.json` is written last.
3. Replaying a successful unchanged snapshot returns `success_no_changes` and does not allocate new topic IDs.

## Crash injection

`run_project(..., crash_after="staging")` raises before durable topic files and before `manifest_latest.json`. Test: `test_crash_before_manifest_does_not_publish`.
