# Full process guide — PKB Narrative v2.2

Interpreter: `.venv\Scripts\python.exe` at the project root  
Working directory: `tier_2/PKB_Narrative`

Live model calls read the environment variable named `CURSOR_API_KEY`. Do not put the secret value in this file, in config, or in logs.

```text
.venv\Scripts\python.exe -m narrative inspect --project LinkedIn-AutoPosting
.venv\Scripts\python.exe -m narrative status --project LinkedIn-AutoPosting
.venv\Scripts\python.exe -m narrative prove-adapter
.venv\Scripts\python.exe -m narrative backfill --project LinkedIn-AutoPosting
.venv\Scripts\python.exe -m narrative refresh --project LinkedIn-AutoPosting
.venv\Scripts\python.exe -m narrative resume --project LinkedIn-AutoPosting --run-id RUN_ID
.venv\Scripts\python.exe -m narrative audit --project LinkedIn-AutoPosting
```

Each run selects exactly one project from `config/projects.local.json`. Scheduling stays disabled.

The runtime processes one source version at a time through N4, N5, and N5b, then N6–N9 write v2.1 topic JSON and Markdown.

A topic is kept only when its subject is useful or interesting as internal project knowledge.

Sources are read-only. Runtime JSON lives under `runtime/` and is gitignored. Generated views live under `views/` and are gitignored.
