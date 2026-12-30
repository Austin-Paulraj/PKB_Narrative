# Pass 1 report

Date: 2026-12-30

## Commands

- `python scripts/purge_v1_artifacts.py --report development/v2_2/purge_dry_run.json`
- `python -m pytest -q`

## Results

Purge dry-run found no remaining v1 sqlite/topic artifacts. DELETE candidates were caches, empty view folders, and a stale lock. Execute deletion was not run.

Adapter hardening:

- Code uses the environment variable name `CURSOR_API_KEY` only
- Missing key fails closed as `auth_unavailable` when no process/user/file source exists
- Prompt transport remains stdin
- Timeout reads `config/runtime.json` `adapter_timeout_seconds` with `PKB_ADAPTER_TIMEOUT` override
- One retry is attempted for timeout or empty nonzero CLI exit
- Launcher still requires `node.exe` and `index.js`

Locking:

- Lock records `run_id`, PID, and process start identity
- Dead owners are recovered
- Ambiguous owners are refused

Pytest after Pass 1/Pass 2 implementation: see synthetic report for the combined suite.

## Gate

Pass 1 tests covering purge dry-run, sqlite-free init, credential name/redaction, stdin, launcher, stale lock, and gitignore were executed in the combined pytest run.
