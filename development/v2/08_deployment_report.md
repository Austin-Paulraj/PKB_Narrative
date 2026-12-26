# Step 8 — deployment report

- Local branch: `v2-implementation`
- Local commit: `f97f099ee836d2c2960520924b0922510ab17155`
- Remote: `https://github.com/Austin-Paulraj/PKB_Narrative.git`
- Push: not completed. `git push -u origin v2-implementation` hung with no credential prompt output and was stopped. Earlier `gh auth status` reported an invalid `GITHUB_TOKEN` and no other logged-in GitHub account.
- PR: not opened
- `main` overwrite: not attempted

## Remote divergence

After fetch, `origin/main` is `e4b62b5`, not the previously observed `586122a`. New remote commits:

- `2bdc2ca` Replace machine paths with paths relative to the project.
- `24d52b7` Replace machine paths with paths relative to the project.
- `e4b62b5` Replace machine paths with paths relative to the project.

Diff from local pre-v2 `17eb264` to `origin/main` is `development/daily_refresh.md` only. Per plan, neither side was discarded and `main` was not merged.

## Included in the local commit

Code, schemas, v2 prompts, tests, synthetic fixtures, development/v2 reports, example config, purge/preflight scripts, updated root/guide/gitignore.

## Excluded

`runtime/`, `data/`, `views/`, `config/projects.local.json`, PKB/PDJ sources, recovery archive, credentials.

## Tests

Synthetic suite: 41+ later preflight/privacy tests passed. Live adapter proof failed: authentication required. Live three-project backfills returned `blocked_policy` / `adapter_not_proven`.

## Limitations

GitHub upload and live topic generation remain blocked on credentials. Local branch is intact.
