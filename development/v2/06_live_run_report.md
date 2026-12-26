# Step 6 — three-project live run report

Inspect ran first and wrote nothing. Live backfill requires a proven adapter. Adapter proof failed with `Authentication required`, so live model calls were not started and no project excerpts were sent.

## Inspect coverage

| Project | Eligible files | Holds |
|---|---|---|
| LinkedIn-AutoPosting | 8 Markdown files: 4 PDJ pages, Agent.md, root, two development notes. `development/temp/` excluded. | none |
| PKB_Narrative | 10 vault docs. `runtime/`, `data/`, `views/` excluded. | none |
| Seal_Game_Dev | 23 Markdown files plus PDJ pages. | `init_source_plan.pdf` → `unsupported_format` |

## Live commands and actual results

```text
python -m narrative backfill --project LinkedIn-AutoPosting
{"status": "blocked_policy", "reason": "adapter_not_proven", "writes": 0}

python -m narrative backfill --project PKB_Narrative
{"status": "blocked_policy", "reason": "adapter_not_proven", "writes": 0}

python -m narrative backfill --project Seal_Game_Dev
{"status": "blocked_policy", "reason": "adapter_not_proven", "writes": 0}

python -m narrative refresh --project LinkedIn-AutoPosting
{"status": "blocked_policy", "reason": "adapter_not_proven", "writes": 0}
```

No-change reruns and controlled cosmetic/meaningful updates on disposable copies were not executed against a live model, because the adapter never passed. No live topic JSON or Markdown was produced. Synthetic T01–T25 remain the only executed topic-pipeline results.
