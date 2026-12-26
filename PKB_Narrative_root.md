---
title: PKB Narrative Root
date-created: 26-12-17
---
***
# PKB Narrative — Root

## What this vault is

Internal project-knowledge topics for one selected Tier 2 vault at a time. The authoritative store is JSON/JSONL plus immutable revisions. Markdown pages are generated views. Topic ids are opaque integers assigned by Python. A day that writes nothing is a success.

This vault does not publish to LinkedIn, push GitHub, edit resumes, or fetch jobs.

## Objects

A source is an allowlisted file and its content hash. An event is one cited activity. A topic groups revisions. A revision is an immutable approved narrative. Topics are kept only when the subject is useful or interesting as internal project knowledge.

## Allowlist

Read-only. Each run selects exactly one project. Related PDJ pages are included only when that project's config names them. `development/temp/`, runtime outputs, secrets, and other vaults are not inputs.

## Status words

`proposed`, `researched`, `prototyped`, `implemented`, `tested`, `validated`.

## Model

Cursor is the only model adapter. Calls are text in and JSON out, with no shell. Fixture tests use an injected responder and are not PKB history.
***
