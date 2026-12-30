# LinkedIn-AutoPosting v2.2 pilot audit

Date: 2026-12-30 22:45

## Scope

Pilot project: `LinkedIn-AutoPosting` plus related PDJ pages. `development/temp` stayed excluded.

Inspected eligible files: 8. Holds at inspect: none.

N2 later held the ambiguous wikilink `Project Dev Journal` rather than guessing a file.

## Run history

Live backfill needed several retries while schema/evidence persistence bugs were fixed:

1. N5b `detail_patch` used keys outside the shipped schema.
2. N5 `history_analysis.unresolved_questions` returned objects instead of strings.
3. N5b cited earlier-file evidence before those events were persisted.
4. Resume skip failed because file-hash and text-hash were compared, and a later empty working context overwrote the seed.

Completed successful run: `run_578f9c0e41aa`, status `success_changed`.

Unchanged refresh: `run_7de1f23173ce`, status `success_no_changes`, `model_calls: 0`, revisions 0.

## Artifacts

- Evidence events: 303
- Document reports: 8
- Knowledge items: 62
- Context revision: 8
- Topics: 8
- Markdown views: `views/LinkedIn-AutoPosting/`

Topic titles:

1. Building posting-method knowledge through tries and concept cards (`proposed`)
2. Proposed workflow from knowledge-base material to posts with human gap-filling (`proposed`)
3. Disclosure boundaries for public proof of engineering work (`proposed`)
4. Research on post structures that show technical ability to hiring managers (`researched`)
5. Evidential limits of LinkedIn posting-optimization advice (`researched`)
6. Candidate rules for selecting, mixing and pacing technical posts (`researched`)
7. Extending a personal posting system to client LinkedIn work (`researched`)
8. Planned posting automation and reported LinkedIn automation restrictions (`proposed`)

No publication-value fields were present in topic JSON. Topic 1 Markdown contains `[S1]` citations.

## Evidence-to-output sample

| topic_id | evidence_id | source | quote present in source | result |
|---|---|---|---|---|
| 1 | ev_109 | September 19th 2026 PDJ | yes | supported |
| 1 | ev_110 | September 19th 2026 PDJ | yes | supported |
| 2 | ev_114 | September 19th 2026 PDJ | yes | supported |
| 3 | ev_085 | September 11th 2026 PDJ | yes | supported |
| 4 | ev_119 | September 19th 2026 PDJ | yes | supported |
| 5 | ev_284 | initial research dump.md | yes | supported |
| 7 | ev_322 | initial research dump.md | yes | supported |
| 8 | ev_129 | September 9th 2026 PDJ | yes | supported |

Sampled quotes were exact substrings of the original files. Topic statuses stayed `proposed` or `researched`; none were marked `validated`.

## Limitations

- Live controlled edit of an original LinkedIn/PDJ source was not performed. Original PKB sources stayed read-only. Edit/crash behavior was covered by synthetic tests.
- Live crash injection was not repeated after the successful store existed.
- Some N5/N5b live outputs needed deterministic normalization onto the shipped schemas.
- Three-project backfill was not run.
- GitHub was not pushed.

## Stop

PKB_Narrative and Seal_Game_Dev live backfills were not started.
