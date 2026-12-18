# Daily narrative refresh

The task is not registered.

Interpreter: `.venv\Scripts\python.exe` at the project root
Working directory: `tier_2/PKB_Narrative`
Schedule: once a day, with no Cursor window required.

Command:

```
..\.venv\Scripts\python.exe -m narrative refresh
```

Registration command, not run by this dry run:

```
schtasks /Create /TN PKB_Narrative_refresh /SC DAILY /ST 07:00 /TR "..\.venv\Scripts\python.exe -m narrative refresh"
```

Registered: no
Reason: adapter_not_proven
