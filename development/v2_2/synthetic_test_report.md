# Synthetic test report

Command: `.venv\Scripts\python.exe -m pytest -q --tb=line`

Working directory: `tier_2/PKB_Narrative`

Result after later normalization tests: **65 passed**, 0 failed, 0 skipped.

Covered:

- Existing T01–T25 topic/privacy/crash fixtures, updated to the file-loop graph
- Shipped v2.2 schema examples
- Extra-property rejection
- Per-source N4/N5/N5b call counts
- `LINK_ITEMS` without `relationship_type`
- Unknown N5b item IDs
- Crash after file commit leaves reports
- Pass 1 credential-name, redaction, stdin, launcher, stale lock, sqlite-free init

Live LinkedIn backfill is a separate Level D run and is not part of this synthetic count.
