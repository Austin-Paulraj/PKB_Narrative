# PKB_Narrative v2.2 — Detailed Guide to the Intermediate JSON Structures and Handoffs

**Purpose:** Explain exactly how the three new prompts use five JSON structures, why each field exists, what information should be preserved for reusable mini-/medium-length project writeups, how Python should validate/persist the results, and how the data reaches the already-established v2.1 final topic format. This document is deliberately more operational and interpretive than the schema reference. **All example project content is fictional.**

## 1. Start with the four different kinds of objects

The earlier design confusion arose because **a source record, evidence event, knowledge item, and narrative topic are not interchangeable**:

| Object | Granularity | Primary function | Who owns it? | Why it must stay distinct |
|---|---|---|---|---|
| Source version | Exact bytes of **one file at one version** | Establish what was actually read; detect edits | N1/N3 Python registry | A file can discuss multiple subjects, and changing one file does not necessarily change a topic. |
| Evidence event | A source-backed, scoped assertion | Exact evidence/quote, claim stage, technical details | N4 + Python quote validation | An event can be routine but crucial; no independent-topic threshold. |
| Document report | One file version's **organized information groups and historical comparison** | Allow later review of what this file contributed and changed | N5 writes semantics; Python persists | One source report can contain several facts and unrelated methods. |
| Project knowledge item | Cross-source informational entity | Maintain current supported mechanism, question, decision, observation and history | N5b proposes integration; Python applies | It organizes evidence without deciding publication-worth or topic boundaries. |
| Narrative topic | Selected coherent subject spanning sources | Reusable explanation with sentence-level citations and immutable revisions | N6 chooses; N7/N8/N9 finalize | Only N6 decides a narrative exists; never one per event or knowledge item by default. |

The file queue, file hash manifest, run journal, and locks are **execution bookkeeping**; they are not alternative knowledge stores. The N5b patch is an **instruction to update** the project knowledge index, not a second current project context.

### One-source file loop

```text
N1 inventory/sha256 -> ordered per-project source queue
N2/N3 reference triage and exact source retrieval
   -> N4 one-source-version evidence JSON -> Python quote/ID validation
   -> N5 one-document history + report JSON -> Python history/ID validation
   -> N5b evidence-linked context patch JSON -> Python applies patch
   -> Python writes per-file report + working context + journal/commit marker
   -> next queued source version (repeat)
After required queue is complete: N6 topic selection -> N7 writing -> N8 validation
   -> N9 final topic revisions + v2.1 Markdown views + promote approved state
```

Do **not** process all three projects' files in a single N4 call. Each project has its own queue and state. A single file may be split into bounded passages for N4 if necessary; N5 must receive the validated combined coverage of that file, not a partial slice mistaken for a complete source.

## 2. The metadata Python owns, regardless of model output

`source_id` identifies a logical source; `source_version_id` identifies actual content. Use SHA-256 over bytes that N3 actually read. Keep the true path, content hash, read time, modification time (if available), origin, privacy, and source-passage locators in the source registry. Do not let model prose produce IDs, hashes or observed modification times.

Store a source/version registry such as `sources.json` and a small run queue. If the content hash and relevant extraction-contract version are unchanged and processing was committed, the file need not be sent back to the model. If its hash changes, process it as a new source version and retain old version evidence. Git history may be optional context, but it is **not required for change detection**.

For per-file result IDs, include the project, logical source, content hash and relevant schema/prompt revision in the idempotency key. A file can be identical on disk but require re-extraction after a schema change. If a source is renamed, only the registry can reassign identity when a match is justified; filename and modified timestamp alone are insufficient.

**Distinguish maturity from currentness:** `tested` means a bounded claim is supported by a test; `current_supported` means the claim remains relevant to the current project understanding. A tested failure can coexist with a proposed fix. Neither implies the fix was implemented, tested or validated.

---

## 3. Structure A: N4 evidence response (`n4_evidence_response_v2_2`)

**Owner:** N4 model returns; Python quote/manifest verifier accepts or rejects evidence. **Cardinality:** zero or more independently verifiable claims for one target source version. **Durability:** accepted events are kept in an evidence store; the full raw response may be stored as a diagnostic if helpful.

### Field groups and why they matter

| Fields | How N4 fills them | What they preserve for future explanations |
|---|---|---|
| `event_key`, `title`, `text` | One concise supported claim; temporary key unique in this response | Makes a factual assertion referenceable without creating a narrative topic. |
| `quote`, `source_id`, `source_version_id`, `source_locator`, `passage_id` | Exact contiguous quote from a supplied target passage, never made-up text | Provides reopenable proof, enabling sentence-cited final narratives and later revalidation. |
| `origin`, `document_type`, `actor`, `time_or_version`, `attribution` | Distinguish local plan/code/test, third-party report, author and actual source version; use unknown where uncertain | Prevents claiming someone else's experimental result was achieved locally, or mistaking a design note for a verified test. |
| `status`, `asserted_stage_text`, `status_basis`, `claim_scope` | Choose established bounded status; quote claimed maturity separately if unverified | Prevents a proposed design from becoming an accomplished implementation, or one passing unit test from being a validated system. |
| `privacy`, `evidence_type` | Record source sensitivity and the kind of assertion | Keeps internal data restricted and guides downstream information retrieval without ranking topic worth. |
| `problem_or_question`, `reasoning` | The source-supported motivation, decision logic, or hypothesis | Supplies the *why* that a medium-length writeup needs; avoids vague “used tool X” prose. |
| `technical_details`, `methods`, `inputs`, `outputs`, `assumptions`, `alternatives` | Store relevant algorithms, structures, transformations, conditions, comparisons and omitted assumptions when actually stated | Supplies the *how*, tradeoffs and scope; makes an eventual writeup self-contained. |
| `observations`, `limitations`, `confidence_note` | What was observed, what remains untested, and which causes are hypotheses | Supports honest results, negative findings, and uncertainty sections. |
| `related_claim_keys` | Only local relationships demonstrable inside this extracted source | Allows N5 to group related evidence without inventing cross-project identity. |
| `coverage` | The exact supplied passage IDs processed, unprocessed, and explanation | Avoids incorrectly asserting that a large source or all its links were covered. |
| `unresolved_questions`, `extraction_notes` | Missing necessary source information, clarifying limits, or absent artifacts | Allows future retrieval/research rather than inventing missing pieces. |

### Rules N4 should use

1. Start with **what this file actually says**. An earlier project summary may help interpret terminology but cannot prove this file's claims.
2. Retain question/problem, method, implementation, negative result and supporting constraints separately **when they have different maturity or provenance**. Do not split one causal observation into five repetitive paraphrases.
3. Preserve technical mechanics: inputs → transformation → outputs, relevant parameters, assumptions, formulas, model/data splits, software state changes, source links and test conditions. A file with only an API call may need little detail; a custom algorithm needs more detail.
4. Do not require successful tests. A researched math derivation, unbuilt method, game mechanic exploration or failed prototype can be retained as `proposed`/`researched`/`prototyped` when supported.
5. Retain routine logs and mundane configuration **as evidence** where they establish a version, constraint, failure, comparison or progress. Whether they deserve a narrative topic is not N4's decision.
6. In the coverage object, `complete_for_supplied_target=true` only means the supplied passage set was inspected; it never means the full referenced project was inspected.

### Fictional example — abbreviated for explanation

The synthetic source `tests/cache_schema.md` contains this exact text:

> After adding the schema field, the local test returned a stale cached payload.

The abbreviated N4 data below omits fields for readability. The accompanying `.example.json` file contains the **complete schema-valid response**.

```json
{
  "claims": [
    {
      "event_key": "evt_local_stale_read",
      "text": "A local test recorded a stale cache payload after adding a schema field.",
      "quote": "After adding the schema field, the local test returned a stale cached payload.",
      "source_id": "SRC-017",
      "source_version_id": "SRC-017_9c72b1ab648cbac3",
      "status": "tested",
      "attribution": "local_observation"
    }
  ],
  "coverage": {
    "target_source_version_id": "SRC-017_9c72b1ab648cbac3",
    "processed_passage_ids": [
      "PAS-017-01"
    ],
    "unprocessed_passage_ids": [],
    "unprocessed_reasons": [],
    "complete_for_supplied_target": true
  }
}
```

---

## 4. Structure B: N5 model response (`n5_document_report_response_v2_2`)

**Owner:** N5. **Input:** validated N4 source events plus (when available) prior version of the same file, relevant existing evidence, historical changes and project knowledge. **Output:** (a) comparative `changes` and `contradictions`; (b) descriptive **document-local knowledge groups**; (c) missing/coverage flags. N5 never writes project-wide context or chooses final narrative topics.

### The historical comparison fields

| Fields | Purpose |
|---|---|
| `changes[]` | Explicit evolution. Separate before and after event keys, kind of change, what happened, why it matters technically, and historical limitations. |
| `change_key`, `change_type` | Local reference and classification (`failure_observed`, `implementation_progress`, `refined_method`, etc.). **Not** CREATE_TOPIC/APPEND_REVISION. |
| `reason_support_type`, `stated_reason`, `reason_is_hypothesis` | Distinguish measured result, observed failure, supported assumption change and unconfirmed causal story. |
| `status_before`, `status_after` | Describe which **specific claim/scope** progressed; never upgrade the entire file/project. |
| `temporal_note` | State verified chronological relation or explicit uncertainty. Processing order is not historic chronology. |
| `unchanged_event_keys` | Identify genuine re-statements so they do not make duplicate project knowledge. A changed hash does not imply new meaning. |
| `contradictions[]` | Record same-scope incompatible accounts, both identifiers and evidence; keep unresolved when no evidence settles them. |
| `unresolved_questions[]` | Missing code, test, document, time or scope that prevents a reliable history conclusion. |

### The document-report fields in N5's response

`document_report` is a **semantic payload**, not yet a complete durable file. It contains `scope_description`, `relation_to_project`, `supporting_evidence_ids`, `information_groups[]`, `history_analysis`, and `coverage`.

`information_groups[]` are **within-document groupings**. A source can have separate groups for a proposed cache method, an experiment, and a research comparison. A group must not be named as an N6 topic or expanded to include unsupported claims from other sources. `facet` indicates content type, not what future format is suitable.

Each group intentionally has:

- `question_or_objective`: what this document component is about;
- `context_and_constraints`: the conditions behind it;
- `method_or_mechanism`: the actual how/why when known;
- `inputs_and_outputs`: for computational methods, experiments, or procedures when relevant;
- `decision_and_rationale`: choices and alternatives with supported reasons;
- `conditions_and_parameters`: settings or assumptions that materially affect the claim;
- `artifacts_and_observations`: paths to code, logs, figures or local results actually inspected/reported;
- `outcomes_and_status_limits`: bounded observed results plus *what has not been verified*;
- `open_questions`: unresolved material; and
- `evidence_ids`: the exact events supporting the group.

**Why this shape is useful:** A later N7 writeup can find the mechanism, decision, test and limitation from one document without rereading a long development log or inventing what the author did. Yet it is still general enough for a math investigation, literature synthesis, game design, software implementation or entrepreneurial hypothesis.

### How N5 compares a changed file

When the same document's SHA-256 changes, N5 receives **both versions' accepted evidence** and their historical report/metadata. It should distinguish: newly added fact, modified assertion, removed textual mention, genuine correction, changed method, updated observed test, and cosmetic editing. Omitting a sentence in a newer revision **does not automatically make an old claim false**. Mark a required revalidation or historical condition rather than silently deleting old evidence. Older evidence must remain reopenable even if no longer present in the current disk file.

### Fictional abbreviated response

```json
{
  "document_report": {
    "scope_description": "A local test observation about cache correctness after an additive schema change.",
    "information_groups": [
      {
        "group_key": "local_group_cache_read",
        "facet": "experiment_or_test",
        "evidence_ids": [
          "EV-017"
        ]
      }
    ]
  },
  "changes": [
    {
      "change_key": "chg_cache_failure",
      "change_type": "failure_observed",
      "new_event_keys": [
        "evt_local_stale_read"
      ],
      "existing_event_keys": [
        "evt_prior_ttl_expectation"
      ]
    }
  ]
}
```

---

## 5. Structure C: persisted document report (`document_report_v2_2`)

**Owner:** N5 provides the semantic `document_report`; **Python** creates the persistent file by adding verified `identity` and promoting referenced history records. It is tied to exactly **one source/version/processing-contract combination** and should be immutable after commit.

### Sections and their purpose

| Section | Filler | What it means |
|---|---|---|
| `schema_version` | Python | Intermediate record compatibility (`2.2-incremental`). |
| `identity` | Python | `project_id`, `source_id`, version hash, source path/URI, real mtime, processed timestamp and N4/N5 prompt versions. This solves replay and source-proof problems. |
| `document_reading` | N5 semantic JSON, validated | Structured explanation of this one document: scope, relation to project, information groups and evidence IDs. |
| `history_analysis` | N5 semantic JSON, validated | Keys to actual registered history changes, repetitions, contradictions, questions, and prior same-source version. |
| `coverage` | N3/N4/N5 + Python checks | Whether the provided passages were processed and which linked/held materials still limit what can be claimed. |

This record does **not** contain every raw quotation, the complete current project summary, or the final narrative topic. Exact accepted N4 claims belong in the evidence store; N5 change records in a separate history store. The report points to them.

Recommended immutable filename: `processing/<source_id>/<content-hash>_<n4-n5-contract-hash>.json`. If the file is reprocessed after prompt/schema revision, keep the earlier artifact under a different processing signature rather than silently overwriting it.

**A no-op is still a successfully processed document**: one document report can have an empty history change list, while the source manifest marks the precise version completed. That prevents duplicate model work on an unchanged rerun.

### Example assembly

The complete `.example.json` in the package shows Python adding the identity and processing metadata to N5's report. The model must **not** fabricate this metadata.

---

## 6. Structure D: N5b patch response (`n5b_accumulation_patch_v2_2`)

**Owner:** N5b proposes only the incremental change; Python validates and applies it. **Input:** latest accepted one-file report, accepted evidence/history IDs, relevant existing `knowledge_items`, project overview/coverage, and any prior conflicts that could affect the integration decision.

### Operations, semantics and required safeguards

| Operation | Allowed when | Effect Python can perform | Reject when |
|---|---|---|---|
| `ADD_ITEM` | New informational entity is not represented by retrieved existing items | Allocate opaque `item_id`, insert supported statement, details, evidence/status refs | Similar item exists but wasn't supplied; fabricated new evidence; item actually only repeats. |
| `EXTEND_ITEM` | An existing item gains a new sourced fact, refinement or test | Append evidence and bounded details; update current statement with support | The text overwrites historical evidence or upgrades an unrelated claim's stage. |
| `SUPERSEDE_ITEM` | N5 explicitly established a version/decision was superseded | Preserve earlier history, update affected item currentness using N5 change ID | Simply because a later file omitted a phrase, or a new idea exists. |
| `MARK_CONTESTED` | N5 identified a genuine unresolved same-scope conflict | Attach both evidentiary accounts and mark contested | The accounts concern different dates, versions or conditions without incompatibility. |
| `LINK_ITEMS` | A genuine sourced relation connects two informational items | Add a **typed relationship** and update derived related-item indexes | Source or target is unknown; `relationship_type` absent; link inferred only from similar titles. |
| `ADD_OPEN_QUESTION` | A source-backed missing check affects project understanding | Add deduplicated question plus available evidence links | Unfounded speculative question introduced as a fact. |
| `NO_OP` | Nothing new changes accumulated understanding | Preserve processing acknowledgment without a substantive context change | Combined with other substantive operations or used to conceal missing relevant prior context. |

N5b should use the **smallest set of supported operations**. It must not create N6 narrative topics or decide that a subject is too boring to preserve. The `detail_patch` can only use the ten predefined `details` keys; arrays add supported facts, scalar strings refine scoped descriptions, and prior states must remain recoverable from evidence/history versions. A document may introduce a plan, tested failure and proposed next step as separate claim stages inside one informational item.

The `overview_patch.replace_summary` is optional (`null` = no change). It is **not** an invitation to rewrite the full project from scratch on every source; only change it when the grounded synopsis materially improves. Never claim overall completion when held source material remains.

### Fictional full patch (validated against the accompanying schema)

```json
{
  "source_version_id": "SRC-017_9c72b1ab648cbac3",
  "operations": [
    {
      "operation": "EXTEND_ITEM",
      "target_item_id": "KI-003",
      "statement": "The project has a recorded local stale-payload failure after a schema-field addition; the root cause and fix remain unverified.",
      "detail_patch": {
        "observations_and_results": [
          "A local cache-read test returned a stale payload after an additive schema change."
        ],
        "limitations_and_unknowns": [
          "The root cause and correctness of any proposed remedy have not been established."
        ]
      },
      "evidence_ids": [
        "EV-017"
      ],
      "history_change_ids": [
        "H-017"
      ],
      "reason": "The local test extends the existing cache-invalidation question rather than creating a new informational entity."
    }
  ],
  "overview_patch": {
    "replace_summary": null,
    "supporting_evidence_ids": [],
    "reason": ""
  },
  "unresolved_integration_questions": [],
  "consumed_document_group_keys": [
    "local_group_cache_read"
  ],
  "coverage_note": "One local test source version inspected; other code and production tests were not inspected in this operation."
}
```

### An important contract clarification

The original v2.2 draft wanted `LINK_ITEMS` to record *why/how* two items relate but did not include a relationship-type field in its JSON Schema. This handoff adds `relationship_type` to the `LINK_ITEMS` variant and adds optional `knowledge_relationships[]` to the accumulated context. This is a narrow correction to avoid silently losing information; it does not introduce narrative-topic linking or change final-topic IDs.

---

## 7. Structure E: accumulated project context (`project_context_v2_2`)

**Owner:** The persistent file is constructed by Python applying valid N5b patches. **Purpose:** A compact, *current* project information index with links into detailed validated evidence, not a giant second copy of all original source documents.

### Field groups

| Fields | What to put in them | Why it matters |
|---|---|---|
| `schema_version`, `project_id`, `context_revision` | Python-owned identity and monotonic revision | Allows migrations and audit/replay. |
| `overview.summary`, `overview.evidence_ids`, `overview.coverage_note` | A succinct grounded description and explicit coverage caveats | Lets N6 understand the project without pretending all files were read. |
| `knowledge_items[]` | One cross-document factual entity, question, method, decision or observation per item | Prevents duplicated file-based summaries from becoming topic spam. |
| `item_id`, `facet`, `subject_key` | Stable semantic anchor and small content-facet classification | Makes lookups and cross-source matching possible without N6 topic creation. |
| `current_statement`, `current_evidence_ids` | Best bounded current description with actual evidence links | Gives N6/N7 a concise starting point and a path back to source. |
| `details` | Rich optional substance: question; motivation/constraints; mechanism; inputs/outputs; assumptions/parameters; alternatives; implementation artifacts; observations; limits; additional facts | Keeps enough information to write clear mini-/medium-length explanations without mandatory domain-specific templates. |
| `claim_stages[]` | `evidence_id`, inherited N4 stage and exact claim scope | Prevents blanket promotion of an untested design merely because a test log exists for another component. |
| `currentness` | `current_supported`, `historical_superseded`, `contested` or `pending_revalidation` | Describes whether an account is still part of current understanding; not whether it works. |
| `history_change_ids`, `source_version_ids` | Links to N5 history and specific source versions | Preserves how knowledge developed and what changed. |
| `related_item_ids`, `knowledge_relationships[]` | Derived lookup links and typed evidence-supported edges | Supports investigation graphs without assigning topic boundaries. |
| `open_questions` | Deduplicated outstanding unknowns, with detailed source explanation in report/history | Makes incomplete exploration useful rather than manufacturing outcomes. |
| `processed_source_version_ids`, `held_or_unprocessed_sources` | Honest coverage bookkeeping | Prevents N6 from treating partial understanding as complete. |
| `integration_history` | Compact commit IDs, not full repeated reports | Enables recovery and audit with minimal duplication. |

### What belongs in a knowledge item?

A **single information entity** is usually the same project question, component, method, decision, experiment or research synthesis across files. It is *not* one item per source file, every claim, or an already named topic. Several items may support one N6 topic. One item can serve multiple future explanatory questions via links and retrieval, without copying evidence.

**Example:** An ML project may have items for dataset split protocol, evaluation methodology, model implementation, and observed failure. N6 might later combine the split protocol and failure into a coherent methodological narrative rather than create four isolated topics.

### Illustrative excerpt of the complete context example

```json
{
  "knowledge_items": [
    {
      "item_id": "KI-003",
      "current_statement": "TTL-only invalidation was proposed; a later local test recorded a stale payload after the schema changed, and the cause remains unresolved.",
      "current_evidence_ids": [
        "EV-010",
        "EV-017"
      ],
      "claim_stages": [
        {
          "evidence_id": "EV-010",
          "status": "proposed",
          "scope": "Prior design expectation"
        },
        {
          "evidence_id": "EV-017",
          "status": "tested",
          "scope": "Local stale-read observation"
        }
      ]
    }
  ],
  "overview": {
    "summary": "The project is investigating cache invalidation after schema changes. A local stale-read test was recorded; no validated fix is established.",
    "evidence_ids": [
      "EV-010",
      "EV-017"
    ],
    "coverage_note": "Only the earlier design note and one test-log source have been considered in this fictional fixture."
  }
}
```

This is an excerpt; the package includes a **complete example that validates structurally** against `project_context_v2_2.schema.json`.

---

## 8. What information must survive for mini-to-medium-length writeups?

The second-round deep research gives a useful principle: **retain causal and technical context before output compression**. A future N7 can shorten a detailed supported explanation, but it cannot reliably reconstruct a missing mechanism, rationale, limitation or source from a one-line summary. The categories below are conditional *knowledge contents*, not future-format labels.

| Information to find and preserve | What later writing can explain | Where best preserved | Research mapping |
|---|---|---|---|
| Question / problem / motivation | Why the work began and what it aimed to establish | N4 claim + N5 group + N5b item `question_or_objective` | A04, A05, D07 |
| Constraints and requirements | Why seemingly obvious methods were inadequate, what shaped decisions | N4 `technical_details`/`assumptions`; N5 group; context `motivation_and_constraints` | A04, A13 |
| Mechanism and method | Inputs, transformations, outputs, algorithm, equations, code/data flow | N4 technical fields; N5 `method_or_mechanism`; context `mechanism_or_method` | A11, A12, A13, X05 |
| Alternatives / tradeoffs | What was considered, what was rejected, and why | N4 `alternatives` + N5 change reasons + context alternatives | A14, C01, C02 |
| Actual implementation scope | Whether an artifact was merely proposed or actually present | N4 status/quote/artifact; per-claim stages in context | C07, C09, C11 |
| Experiment / observation / result | What actually happened; conditions, data, measurements, negative results | N4 observations/limitations + N5 history + context results | A13, C14, D12 |
| Evolution and corrections | How the design changed over time without hindsight | N5 changes/contradictions, context history IDs | A18, C03–C08 |
| Limitations / uncertainty / next check | Why a conclusion is provisional and what would resolve it | All layers, specifically N4 `confidence_note`, N5 unresolved, context open questions | A05, C13, X03 |
| Provenance and attribution | Reopen the original source; distinguish user work and third-party reports | N4 quotes, source registry, report and context evidence IDs | C07, C09 |
| Cross-document connections | Combine sources into coherent explanations without duplicate facts | N5b knowledge items and typed relations | X02, X05, X07 |
| Coverage and missing sources | Avoid declaring complete project understanding from partial input | N4 coverage; N5 report coverage; context coverage note | Source/owner safeguards |

### Conditional domain details (not separate output format schemas)

- **ML/data science:** dataset identity, split protocol/leakage, preprocessing, model/training conditions, baselines, evaluation design, observed statistics only if recorded, limits to generalization.
- **Software/LLM agents/DBs:** state transitions, persistence semantics, dependencies, schemas, retry/error behavior, modular interfaces, correctness tests, resources and tradeoffs.
- **Graphics/game development:** coordinate systems, geometry/UV/normal/shader mechanisms, asset and control-state relationships, observed render/play behavior, referenced visual artifacts and what has not been inspected.
- **Theory/mathematics:** definitions, domain assumptions, derivations, transformations, unproven implications, related literature and planned checks, not a forced implementation status.
- **Research/literature:** governing question, comparison axes, attributed external findings, local synthesis, disagreements and gaps; never claim another paper's results as the project's results.
- **Entrepreneurial/operational:** user/system problem, stated hypothesis, constraints, approach, real observations or feedback when present, and uncertainties; no requirement for invented revenue or audience metrics.

### What to omit from *overview* but not necessarily from evidence

Routine package instructions, entire raw logs, pasted code, full research articles and exact verbose source quotes can remain in lower-level evidence storage. The overview and knowledge item should provide navigable, evidence-linked explanations and key parameters; it should not repeat those raw bytes. **Omitting from the summary is not deleting the evidence.**

### Do not introduce inappropriate output-purpose fields

No `publication_value`, `linkedin_potential`, `github_potential`, `publication_intentions`, audience preference, format type, recruiter-readiness or writing-channel score. Information can later support a tutorial, technical explainer, blog, paper, README or short post **without the ingestion system deciding that now**. Keep factual mechanisms and reasoning rather than “hook-worthy” categories.

---

## 9. Python persistence and crash safety: where each JSON lives

```text
runtime/projects/<project_id>/
  sources.json                         # source registry, versions, hashes, processing flags
  project_state.json                   # last approved/committed project understanding
  runs/<run_id>/queue.json             # ordered source-version work queue + status
  runs/<run_id>/working_context.json   # intermediate project context updated per file
  runs/<run_id>/commit_journal.jsonl   # per-file durable commit IDs and outcomes
  processing/<source_id>/<hash>_<contract>.json
                                       # immutable N5 document report with identity
  evidence/<source_id>/<hash>/...      # accepted N4 events and source/quote locators
  history/<run_id>/...                 # N5 changes, contradictions, traceability
  topics/<topic_id>/...                # existing final v2.1 topic JSON/revisions
```

This is a **logical layout**, not a directive to make every JSON object a separately duplicated file. The source queue/status, per-file results, working context, and final topics have different purposes. The original PKB source material stays read-only. Runtime storage must be excluded from Git staging.

### Required transaction invariants

1. N3 reads consistent bytes and verifies source hash. If the file changes during read, retry or mark the source version unstable; never cite inconsistent contents.
2. N4 emits events, Python verifies quotation substrings and resolves their ID/locator to the actual N3 target manifest. Never register an invented source.
3. N5 compares accepted evidence with actual prior source versions, producing changes and descriptive groups. Python validates references before writing durable history records.
4. N5b proposes patches; Python checks target IDs, `detail_patch` keys, evidence identity, status fidelity, typed relationships, and historical prerequisites.
5. A per-file commit uses an immutable idempotency key, a journal/commit marker and atomic replacement of individual JSON files. **`os.replace` does not give atomic multi-file transactions**; the journal enables recovery/replay.
6. Only after all per-file artifacts are validated and durably committed can Python mark the queue item COMPLETE. On crash, resume from last successful commit, never from an unverified partial file.
7. The final N6–N9 transaction promotes working context to `project_state.json` after approved downstream processing. An interrupted/held run must not overwrite the last successfully approved state.
8. Unchanged source hashes reuse valid processing artifacts unless prompt/schema reprocessing is intentionally required. A modified file is compared with the previous version rather than silently overwriting it.
9. A lock is per project and ensures one writer; stale recovery checks process liveness/start identity. Pre-run cleanup may remove abandoned **temporary** files after verifying state, but must not purge committed evidence, context or topics.
10. Held/unreadable sources remain explicit in the source registry and `held_or_unprocessed_sources`. They do not silently vanish because other sources were completed.

### Memory and scalability

- Do not send all three projects or all project files into one model call.
- N4 receives one source version or a bounded subset of its passages. N5 receives accepted events and **relevant** previous project evidence. N5b receives the validated file report plus **matching candidate knowledge items**, not the entire raw project corpus.
- Keep project context as a **navigable, enriched index**, not a repeated transcript. N6/N7 can retrieve detailed source reports and evidence on demand.
- Avoid a giant rewriting operation for each file: N5b returns small patch operations, and Python applies them.

---

## 10. Example: the full five-step data path

This fictional fixture imagines an earlier design note (`EV-010`) proposing TTL-only cache expiry, followed by a local test document (`EV-017`) showing a stale cached payload after a schema-field addition. It is constructed to illustrate **scope, currentness, historical comparison, and provenance**, not to assert anything about your real PKB projects.

1. N3 registers the test source and its actual hash, supplying the exact passage in the fixture.
2. N4 extracts `evt_local_stale_read`, with source-version ID, exact quote, and claim status `tested` for the local observation. Python accepts/registers it as `EV-017`.
3. N5 links this to the earlier `evt_prior_ttl_expectation` and emits `chg_cache_failure`, plus the document-local `experiment_or_test` group. Python registers history `H-017` and assembles the immutable N5 document report.
4. N5b sees the existing cache method item `KI-003` and emits an `EXTEND_ITEM`, not `ADD_ITEM` and certainly not `CREATE_TOPIC`. Python applies the new evidence, limited test details, and `H-017` reference.
5. The working context now contains one updated informational item, with `EV-010` = `proposed` and `EV-017` = `tested` in separate claim scopes. When the project queue finishes, N6 can decide whether that investigation warrants a narrative, and N7 can reopen the cited evidence rather than taking the overview on faith.

**The complete, schema-validated JSON for each stage is packaged in the five matching `.example.json` files.** Each example has been checked against its JSON Schema. Semantic validators still need actual manifest/evidence/history registries; these fixtures alone do not prove live correctness.

---

## 11. Which modules and prompts must Cursor alter?

| Location | Needed change | What must remain unchanged |
|---|---|---|
| `shared_context_v2.md` | Add N5b and the working-vs-committed current-context distinction | Scope, privacy, exact source rules, claim-stage truth |
| `extract_evidence_v2.md` → N4 v2.2 | One target source version; explicit coverage; same detailed claim fields | No topic interest, cross-file history, file writing |
| `compare_history_v2.md` → N5 v2.2 | Produce document report plus change analysis; compare earlier versions | No topic registry decisions or project-wide merge |
| **New** `n5b_accumulate_project_context_v2_2.md` | Integrate validated document report via constrained operations | No source re-extraction, independent history judgment or topic creation |
| `graph.py` and node runners | Per-source N3–N5b loop with durable commit, routing and queue | Downstream N6–N9 decision ownership |
| Storage, source registry and validators | Implement five contracts, journal, source versioning, typed relations, idempotency | Existing v2.1 final topic record and renderer |
| N6/N7 model input builder | Supply working context, selected detailed items/reports/history and exact evidence | Existing curated-topic prompt and sentence-cited output rules |
| N8 | Check that intermediate summaries don't become unsupported evidence | No N6 topic-worth re-vote |

### Acceptance fixtures (minimum)

1. **One-source mixed stages:** a proposed method, local tested failure and third-party source claim stay separately attributed with distinct maturity.
2. **Two-source extension:** second file implements first-file design but has no tests; N5b extends existing item, does not label it tested.
3. **Cosmetic revision:** changed file hash but unchanged meaning → history no-op; no new topic revision.
4. **Explicit supersession:** N5 source-backed replacement allows N5b `SUPERSEDE_ITEM`, old evidence remains.
5. **True contradiction:** N5 records both accounts; N5b `MARK_CONTESTED` preserves scope and uncertainty.
6. **Missing old passage:** older file removes a sentence; no automatic factual deletion; mark revalidation if necessary.
7. **Out-of-order files:** queue processing order cannot fabricate chronology; source dates/version evidence controls temporal claims.
8. **Partial and held sources:** coverage caveats travel through N6/N7; final output does not falsely claim a complete project read.
9. **Crash after file report before context write:** recovery/replay produces one integrated commit, never duplicates evidence or loses the prior approved context.
10. **N5b typed relation:** `LINK_ITEMS` without a `relationship_type`, or referencing an unknown item, is rejected by schema/semantic validation.
11. **Long document:** N4 source-level passage subcalls are consolidated before N5, preserving coverage and exact quotes.
12. **Unchanged rerun:** zero model calls for unchanged files under the same compatible prompt/schema versions; no new topic revisions.

---

## 12. Research trace and scope of claims

The extraction requirements derive from the finalized converged v2.1 prompts and research themes such as A04/A05/A09/A13 (context, decisions, detailed methodology), C07/C09/C11 (provenance and maturity), D07/D12 (unfinished research and exploratory evidence), X05 (future explanatory completeness). Historical comparison derives from A14/A18 and C01–C08/C13–C14 (changes, contradictions, failures and uncertainty). N5b is a **new engineering integration stage**, not a stage empirically proven by the 89-answer research; it consumes earlier stages' evidence and follows X02/X03/X06/X07 (conditional content, truth vs value, no publication classification, exclusive decision authority). Topic-worth criteria B01–B25 remain owned by N6; narrative completeness requirements A01–A03 and others guide which underlying facts must survive but remain N7/N8 writing checks.

Eight specialist research questions have limited or unresolved evidence: A05, A08, A09, A13, B04, C05, D08 and D11. Do not turn speculative field minima or visual-demo prescriptions into absolute constraints. No online research, real-project test, or user project-data read is claimed by this handoff; the examples are synthetic design fixtures.

## 13. What the schema checks do NOT prove

The five Draft 2020-12 validators can prove that model output conforms to allowed JSON fields, types and enums. They do **not** prove that the model read the document, that the exact quote exists, that two records really match, that a cause is established, or that the final narrative is useful. Those require source-manifest checks, provenance and history validators, plus the controlled pilot and manual audit. The schemas must not become a false signal of correctness.
