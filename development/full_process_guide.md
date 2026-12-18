# Full process guide — PKB Narrative

This file is the run guide for `tier_2/PKB_Narrative`. It describes what the vault is for, what a run is allowed to read, and the exact steps the program takes when you ask it to run.

The interpreter is `C:\Austin\PKB_project\.venv\Scripts\python.exe`. That environment belongs to this repo. It is not the system Python. From `tier_2/PKB_Narrative`, the command form is:

```text
C:\Austin\PKB_project\.venv\Scripts\python.exe -m narrative <command>
```

`CURSOR_API_KEY` is read from the environment inside the process. It is not written into this guide, the database, or the audit.

## What belongs in the store

A topic is kept only when it could become a LinkedIn post or a GitHub page aimed at getting a job. Two kinds of material qualify:

- Work on building, making, or ideating a real project that involves creativity or coding.
- The author's own work making money, or running a small business, startup, or other venture.

Predictions of future card types, deck-play lines, shop catalogs, scraped fee tables, and glossary study do not qualify. The first backfill was pruned to this rule. The extract prompt now states the same rule, so a later refresh is not supposed to put those classes back.

## What a run reads

Sources are read-only. The run does not write Tier 0, the Tier 1 copy, or any other Tier 2 vault.

Eligible:

- Every dated note under `tier_1/Austin_PKB_Copy/Development Journal Folder/Project Dev Pages`.
- `Agent.md` and `*_root.md` for `tier_1/Agent_Operative_KB` and `tier_1/Agent_Ingestion_KB`.
- For each other Tier 2 project: `Agent.md`, `*_root.md`, and `development/**/*.md`.

Not eligible:

- Tier 0, `Journal/`, raw ingest, Food notes, concept indexes, dev logs.
- `development/temp/`, `step0_raw/`, `.obsidian/`, and this vault itself, including `data/` and `views/`.
- Symlinks, paths that climb out of a root with `..`, and files larger than 200,000 bytes.

A file outside the roots is never discovered. A file inside the roots that is too large or excluded is discovered and then skipped before any model call. Those two outcomes are different.

## Commands

| Command | What it does |
|---|---|
| `narrative backfill` | Walks the historical allowlist in batches of 25 files that still need work. A later backfill of an unchanged file does nothing. |
| `narrative refresh` | Same pipeline, and also notices renames and deletions since the stored hashes. It does not assume the last success was yesterday. |
| `narrative add --source <path> --claim <text> --quote <verbatim> --status <word>` | One file you name. The quote still has to appear in that file. |
| `narrative backfill --dry-run` | Lists eligible files and writes nothing. |
| `narrative prove` | Attempts the SDK smoke call. On this Windows machine that call fails before a prompt is sent. |
| `narrative schedule` | Writes the daily command into `development/daily_refresh.md`. It does not register Task Scheduler. |

The notebook `Narrative_Inspect.ipynb` calls the same functions. A dry run there does not create the database.

## What happens when a live run starts

1. The process checks `development/adapter_proof.json`. A live run is allowed only when shell, force, and yolo are all false, and the file says the ask-mode route is unlocked. If the key is missing, the run stops as `blocked_privacy_or_secret` and does not pretend the day was empty.
2. One lock file, `data/narrative.lock`, is created. A second run exits instead of writing twice.
3. Eligible files are listed in path order.
4. Each file is hashed. If that hash is already stored as processed, the file is skipped and the model is not called.
5. The batch takes the first 25 files that still need work.
6. For each of those files the steps under "One file" run.
7. The database transaction for the batch is committed. Views and `views/manifest_latest.json` are regenerated from the committed rows. A failed batch does not replace the last good manifest with an empty success.
8. The next invocation continues with the next 25. When every remaining file is unchanged, the status is `success_no_changes`.

Statuses stay distinct: `success_no_changes`, `success_with_changes`, `blocked_privacy_or_secret`, `failed_or_partial`. A blocked or failed run is not a quiet day.

## One file

1. Python resolves the path and applies the allowlist. This happens before a model call.
2. The file text is read and hashed. The source row stores the path, project, privacy label, and hash. A new hash by itself is not a new narrative.
3. If an older quote from this source is no longer in the file, that revision stays in the database and its validity becomes `unsupported_currently`. The text of the old revision is not rewritten.
4. The text is split into chunks of about 8,000 characters. A few lines of overlap are kept so one claim is not cut in half. The model receives the chunk, not the vault.
5. The chunk is sent to the Cursor CLI in ask mode. The flags `--force` and `--yolo` are not used. The CLI workspace is an empty temporary directory, so the only source text in the call is the chunk in the prompt. The prompt is `prompts/extract_v1.md` plus that chunk.
6. The model must return JSON claims. Each claim has text, a verbatim quote, a status word, a privacy suggestion, a title, and whether it has publication value. Python retries a bad response once. Two failures mark the file failed, and it is not treated as processed.
7. Python checks the claim before anything is stored:
   - The quote is a substring of this file version.
   - The quote is long enough to carry the claim.
   - The status is one of `proposed`, `researched`, `prototyped`, `implemented`, `tested`, `validated`.
   - `tested` or `validated` requires the quote itself to record a pass. A plan to test does not.
   - `implemented` or `prototyped` requires the quote to name something that was built. A charter sentence does not.
   - A number in the claim that is not in the quote is rejected.
   - An outside paper's result does not prove the author's work.
   - Publication value must be true, and the claim must fit the job-facing rule above.
   - The model may suggest `internal`, `restricted`, or `unknown`. It cannot set `public_approved`. Unknown and restricted are not public.
8. If the same quote or the same claim is already stored, Python does not open a second topic. A second source for the same quote can be linked to the existing topic.
9. Otherwise Python loads a few existing topics whose titles share words with the claim. The match prompt, `prompts/match_v1.md`, asks for one decision: `NO_OP`, `APPEND_REVISION` with an existing id, `CREATE_TOPIC`, or `UNCERTAIN`. The model does not allocate an id.
10. Python checks that decision. `UNCERTAIN`, or an append aimed at a topic that was not in the candidate list, is held and not written. `CREATE_TOPIC` inserts a new row and SQLite assigns the integer. `APPEND_REVISION` adds a new immutable revision and keeps the old one.
11. The page body is three short sections: Idea, Method investigated, Publication angle. Each substantive sentence keeps an `[S1]` mark. The source list stores the path and the hash.
12. The file's processing state is saved with the hash. The next run skips it until the bytes change.

A rename is recognized on `narrative refresh` when the old path is gone and exactly one new file has the same hash. The source id stays. A second file that merely has the same bytes is a different source, and the same claim does not become a second topic. Deleting a file does not delete history. The source is marked removed and current revisions move to `needs_review`.

## What is stored

SQLite at `data/narrative.sqlite` is the store. These are the tables that matter:

- `sources` and `source_versions` — path, hash, privacy, first and last seen.
- `events` — one cited activity.
- `topics` — opaque integer id, title, short description. The id has no meaning of its own. After the prune, the remaining ids were rewritten to `1..N` with no gaps.
- `revisions` — append-only page text, status, prompt hash, and a separate validity field.
- `revision_evidence` and `topic_events` — which sources and events support which topic. One topic can cite several sources. One event can support more than one topic.
- `runs` and `source_processing_state` — what each run did, so a later run can catch up.
- `holds` and `rejections` — uncertain matches and failed claims. The rejection row stores a reason and a path, not the passage.
- `publication_events` — reserved so a later module can derive `Published?`. This vault never writes a successful publication.

There is no backup of the database. Losing the file loses the history. Exports are views, not a recovery copy.

## What you see afterward

`views/topics/<id>.md` is one current page. The header is `Topic: <id> | Revision: <n> | Status: <word>`. Restricted evidence is not used as the page body. `views/topics.csv` is the same set without quotes. `views/public/` stays empty unless a row is actually `public_approved`. `views/` is gitignored.

`development/audit.md` from the backfill lists counts only: topics, revisions, events, sources, holds, rejections, privacy labels, and rejection reasons. It does not copy journal text.

`development/backfill_progress.txt` is one line per batch: status and those counts.

## How the model is called on this machine

The SDK local bridge, with an empty tool list, fails on Windows with WinError 10038 before a prompt is sent. Live extraction therefore uses the installed Cursor CLI, `agent`, in ask mode. Ask mode is the CLI's read-only mode. The command does not pass `--force` or `--yolo`. Sandbox mode is not available on Windows, so that flag is not sent. The CLI's workspace is an empty temp directory, and source text arrives only inside the prompt.

`narrative prove` still attempts the SDK smoke call and records the bridge failure. It does not by itself unlock a backfill.

## Dedup rule

These files were read and none of them defines when two narratives are the same narrative:

- `tier_1/Agent_Ingestion_KB/log.md`
- `tier_2/KB Ingestion/KB-Ingestion_root.md`
- `tier_2/KB Ingestion/Agent.md`
- `tier_2/KB Pending Changes/KB Ingestion Pending Changes/Pending Append Vs New.md`

The last of those is about concept pages in the copy PKB. It is not a narrative rule. Matching uses method card M1: same evidence and no new claim is a no-op. A new claim on the same theme appends a revision. A genuinely different claim may open another topic. There is no similarity percentage.

## What this vault does not do

It does not draft LinkedIn posts, update GitHub, edit a resume, fetch jobs, or apply to anything. It does not register the daily scheduled task. A draft is not a publication. A private repository would not be permission to upload this database.
