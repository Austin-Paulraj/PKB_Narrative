# Step 5 — synthetic and integration test report

Command:

```text
C:\Austin\PKB_project\.venv\Scripts\python.exe -m pytest tests/test_v2.py tests/test_purge.py tests/test_narrative.py tests/test_adapter_privacy.py -q --tb=line
```

Result: **41 passed** in 15.30s. Fixture responder: `tests/scripted.py`. No live model calls in this suite.

| Test | Result |
|---|---|
| T01 Scope restriction | pass |
| T02 Routine evidence retention | pass |
| T03 External attribution | pass |
| T04 Plan versus code | pass |
| T05 Reported completion, uninspected artifact | pass |
| T06 Failed test status | pass |
| T07 Changed hash, same meaning | pass |
| T08 Same question, method replacement | pass |
| T09 Distinct mechanism, two topics | pass |
| T10 Duplicate topic title paraphrase | pass |
| T11 Incomplete theory | pass |
| T12 Research-only comparison | pass |
| T13 Conflicting documents / HOLD | pass |
| T14 Wrong quote blocked | pass |
| T15 Unsupported claim HOLD | pass |
| T16 Thin narrative REVISE then APPROVE | pass |
| T17 Repetition REVISE | pass |
| T18 Bounded revision then HOLD | pass |
| T19 Exact citation view | pass |
| T20 Replay safety | pass |
| T21 Quiet run | pass |
| T22 Failed retrieval not success_changed | pass |
| T23 Source moved preserves history | pass |
| T24 Injection/privacy | pass |
| T25 Cross-domain create | pass |
| Purge dry-run / execute / symlink / rerun | pass |
| SQLite store retired | pass |
| Crash before manifest | pass |
| v2 init does not create sqlite | pass |
| Live run blocked until adapter proven | pass |
| `.gitignore` covers runtime/data/views/local config | pass |

Adapter proof command `python -m narrative prove-adapter` was executed separately. Actual result: `proven: false`, reason `Authentication required`. See `02_cursor_adapter_proof.json`.
