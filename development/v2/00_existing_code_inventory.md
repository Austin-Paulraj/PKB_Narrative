# Existing code inventory — 2026-12-26

Local repo: `tier_2/PKB_Narrative`  
Branch: `main`  
Remote: `https://github.com/Austin-Paulraj/PKB_Narrative.git`  
HEAD before v2 work: `17eb264` (ahead of `origin/main` by 1)

## Python / packages observed

- Interpreter used for this implementation: `C:\Austin\PKB_project\.venv\Scripts\python.exe` (3.12.6)
- langgraph 1.3.4
- pydantic 2.14.4
- pytest 9.2.0
- cursor-sdk 1.6.0

## v1 files retired or replaced

| Path | v1 role | v2 action |
|---|---|---|
| `narrative/graph.py` | placeholder nodes | replaced with real N1–N9 StateGraph |
| `narrative/store.py` | SQLite | retired; import raises |
| `narrative/cli.py` | SQLite/views/publication | replaced with v2 commands |
| `narrative/pipeline.py` | monolithic v1 execute | replaced with run controller |
| `narrative/policy.py` | publication_value gate | privacy/quote/status only |
| `narrative/render.py` | SQLite views | deterministic v2.1 renderer |
| `narrative/discover.py` | all-Tier-2 scan | unused by v2 runtime |
| `shared/cursor_llm.py` | extract/match v1 | generic `complete_json` |
| `prompts/extract_v1.md`, `match_v1.md` | v1 prompts | retained on disk, not loaded |
| `config/sources.json` | all-project scan | REVIEW leftover; v2 uses project config |

## Generated v1 artifacts

Purged in Step 0. Recovery archive is outside the repo.
