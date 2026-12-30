# PKB_Narrative v2.2 preflight inventory

Recorded 2026-12-30 21:06 local. Inspection only. No PKB/PDJ source files were modified. Uncommitted local fixes were preserved.

## Working tree

- Branch: `v2-implementation` tracking `origin/v2-implementation`
- HEAD: `c30a732` `Update the deployment checklist with the local commit and remote-divergence stop.`
- Dirty files kept:
  - `config/runtime.json`
  - `development/v2/02_cursor_adapter_proof.json`
  - `narrative/cli.py`
  - `narrative/nodes.py`
  - `shared/cursor_llm.py`
  - `tests/test_adapter_privacy.py`

Uncommitted local corrections already present:

- N4 extracts one source record at a time
- Prompt is passed on stdin, not argv
- Adapter timeout default 600 seconds
- Windows User-env load of `CURSOR_API_KEY` when Process env is empty
- CLI launcher skips `pending-launchers`

## Interpreter and CLI

- Python: 3.12.6 in the project `.venv`
- `langgraph` importable; `pydantic` 2.14.4; `pytest` 9.2.0
- `jsonschema` was not installed at preflight
- Cursor CLI: user-local `cursor-agent` install
- Version folder `2026.12.23-045d656` contains `node.exe` and `index.js`
- `pending-launchers` has neither binary

## Credential name only

- Variable name: `CURSOR_API_KEY`
- Process: unset
- User: set
- Machine: unset
- Value was not read into this report

## Current runtime shape

- Graph is linear `N1→N2→N3→N4→N5→N6→N7→N8→N9`
- No N5b node, prompt, schema, or test
- Store is JSON/JSONL; SQLite file is absent
- Live runs fail closed unless `development/v2/02_cursor_adapter_proof.json` has `"proven": true`
- Current proof file is locally `proven: true`

## Runtime leftovers

LinkedIn-AutoPosting:

- `last_successful_run_id`: null
- 8 N3 snapshots, including ~94 KB `ver_src_007_001.txt`
- no `evidence.jsonl`, no topics
- `run.lock` contains PID `20492`; that process is not alive

PKB_Narrative and Seal_Game_Dev: empty initialized stores, no lock.

## Inspected LinkedIn source set

Eight eligible files: four PDJ pages, `Agent.md`, `LinkedIn-AutoPosting_root.md`, `development/init_research.md`, `development/initial research dump.md`. `development/temp` remains excluded.

## Purge dry-run

Command: `python scripts/purge_v1_artifacts.py --report development/v2_2/purge_dry_run.json`

- DELETE 47: `__pycache__`, `.pytest_cache`, empty `views/` folders, stale `run.lock`
- No `data/narrative.sqlite`, `views.rar`, or v1 topic pages remain
- Execute deletion was **not** run. Cache folders are not v1 narrative stores. The stale lock is handled by lock recovery, not the v1 purge.

## Spec copy

v2.2 source package copied unmodified into `development/v2_2/spec/`, including extracted ZIP contents. Originals under LinkedIn temp were left unchanged.

## Gate P1.0

Inspection changed no PKB sources and discarded no uncommitted code.
