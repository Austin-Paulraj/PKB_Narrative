---
title: PKB Narrative Root
date-created: 26-12-17
---
***
# PKB Narrative — Root

## What this vault is

Publication-facing history for the PKB projects. The store is SQLite. Markdown pages and CSV files are generated views. Topic ids are opaque integers from the database. A day that writes nothing is a success.

This vault does not publish to LinkedIn, push GitHub, edit resumes, or fetch jobs.

## Objects

A source is an allowlisted file and its content hash. An event is one cited activity. A topic groups revisions. A revision is an immutable page. Validity (`current`, `needs_review`, `unsupported_currently`) sits beside the revision and does not rewrite it.

`Published?` is not set here. No row in this phase is a successful publication.

## Dedup rule

Files inspected on 17 December 2026:

- `tier_1/Agent_Ingestion_KB/log.md` — process log, no narrative dedup rule.
- `tier_2/KB Ingestion/KB-Ingestion_root.md` — charter. Points at pending notes. No narrative dedup rule.
- `tier_2/KB Ingestion/Agent.md` — link to the root only.
- `tier_2/KB Pending Changes/KB Ingestion Pending Changes/Pending Append Vs New.md` — append, domain-new, or skip for **concept pages** in the copy PKB. It is not a rule for narrative topics.

No inspected file states how two narratives are the same narrative. Method card M1 is the rule. Same evidence and no new claim is a no-op. A new claim on the same theme appends a revision. A different claim may open another topic. There is no similarity percentage.

## Allowlist

Read-only. Tier 0, journals outside Project Dev Pages, Food notes, concept indexes, dev logs, `development/temp/`, `step0_raw/`, secrets, and this vault's `data/` and `views/` are not inputs.

Project Dev Pages are inputs, including workout and trading notes that live there. A claim with no professional publication value is rejected and the private sentence is not copied into the audit.

Tier 2 inputs are `Agent.md`, `*_root.md`, and `development/**/*.md` outside the excluded trees. A charter alone cannot support `implemented` or `tested`.

## Status words

`proposed`, `researched`, `prototyped`, `implemented`, `tested`, `validated`.

## Loss

There is no backup of the SQLite file. Losing `data/narrative.sqlite` loses the narrative history. Exports are views, not a recovery guarantee.

## Model

Cursor is the only model adapter. Calls are text in and JSON out, with no shell. If the key or the tool lock is missing, real ingestion does not run. Fixture tests use an injected responder and are not PKB history.
***
