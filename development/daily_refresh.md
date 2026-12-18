# Daily narrative refresh

The task is not registered.

Interpreter: `C:\Austin\PKB_project\.venv\Scripts\python.exe`
Working directory: `C:\Austin\PKB_project\tier_2\PKB_Narrative`
Schedule: once a day, with no Cursor window required.

Command:

```
"C:\Austin\PKB_project\.venv\Scripts\python.exe" -m narrative refresh
```

Registration command, not run by this dry run:

```
schtasks /Create /TN PKB_Narrative_refresh /SC DAILY /ST 07:00 /TR ""C:\Austin\PKB_project\.venv\Scripts\python.exe" -m narrative refresh"
```

Registered: no
Reason: adapter_not_proven
