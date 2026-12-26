# Full process guide — PKB Narrative v2

Interpreter: `C:\Austin\PKB_project\.venv\Scripts\python.exe`  
Working directory: `tier_2/PKB_Narrative`

```text
C:\Austin\PKB_project\.venv\Scripts\python.exe -m narrative inspect --project LinkedIn-AutoPosting
C:\Austin\PKB_project\.venv\Scripts\python.exe -m narrative prove-adapter
C:\Austin\PKB_project\.venv\Scripts\python.exe -m narrative backfill --project LinkedIn-AutoPosting
C:\Austin\PKB_project\.venv\Scripts\python.exe -m narrative refresh --project LinkedIn-AutoPosting
C:\Austin\PKB_project\.venv\Scripts\python.exe -m narrative audit --project LinkedIn-AutoPosting
```

Each run selects exactly one project from `config/projects.local.json`. Scheduling stays disabled.

A topic is kept only when its subject is useful or interesting as internal project knowledge.

Sources are read-only. Runtime JSON lives under `runtime/` and is gitignored. Generated views live under `views/` and are gitignored.
