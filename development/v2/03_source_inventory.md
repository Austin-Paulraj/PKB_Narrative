# Step 1 — three-project source inventory

Each live run selects exactly one project. Paths below are relative to `PKB_project`. Absolute vault paths stay in gitignored `config/projects.local.json`.

## LinkedIn-AutoPosting

- Tier 2 root: `tier_2/LinkedIn-AutoPosting`
- PDJ chapter: `tier_1/Austin_PKB_Copy/Development Journal Folder/Project Dev Pages/LinkedIn-AutoPosting`
- PDJ pages observed: September 8, 9, 11, and 19 2026
- Eligible Markdown: `Agent.md`, `LinkedIn-AutoPosting_root.md`, `development/init_research.md`, `development/initial research dump.md`, plus the four PDJ pages
- Excluded: `development/temp/` and research dumps under that tree
- Link forms: YAML frontmatter, Obsidian wikilinks, Markdown headings
- `external_sources`: review
- Bounds: depth 2, 30 references per run

## PKB_Narrative

- Tier 2 root: `tier_2/PKB_Narrative`
- PDJ chapter: none authorized
- Eligible: vault docs only — `Agent.md`, `PKB_Narrative_root.md`, `development/**/*.md`
- Never inputs: `runtime/`, `data/`, `views/`, `.git`, caches
- No related PDJ chapter is configured

## Seal_Game_Dev

- Tier 2 root: `tier_2/Seal_Game_Dev`
- PDJ chapter: `tier_1/Austin_PKB_Copy/Development Journal Folder/Project Dev Pages/Seal_Game_Dev`
- PDJ pages observed: November 30 and December 2 2026
- Eligible Markdown: `Agent.md`, `Seal_Game_Dev_root.md`, `development/past_rules.md`, `development/tcg_gameplay_mechanics/*.md`, plus the two PDJ pages
- `init_source_plan.pdf` is present. PDF text extraction is not implemented; N3 records HOLD / unsupported rather than inventing text
- Link forms: Markdown, Obsidian wikilinks, PDF at vault root

## Shared policy

- One project per run
- Read-only toward source vaults
- Unsupported formats HOLD
- No full-PKB scan
