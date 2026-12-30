# PKB_Narrative v2.2 — Canonical Intermediate JSON Structures

**Scope:** These are the exact proposed intermediate contracts for per-file N4→N5→N5b processing. The schema files in the package are intended for programmatic Python/`jsonschema` validation. **The final topic JSON and Markdown output remain the converged v2.1 formats.**

This Markdown contains the **full five JSON Schema definitions**; none is a shortened pseudo-schema. All use JSON Schema Draft 2020-12 and strict `additionalProperties` rules where specified. JSON Schema validation is *necessary but insufficient*: Python must independently verify source IDs, evidence quote substrings, hash consistency, claim stages, privacy, relationship references, patch preconditions, idempotency, and repository boundaries.

## Information flow

| Record | Author / owner | Durable? | Contains | Avoids |
|---|---|---|---|---|
| `n4_evidence_response_v2_2` | N4 model, Python validated | Accepted claims/events are stored, response can be run diagnostic | Independent claims + quote and passage coverage | topic selection or history matching |
| `n5_document_report_response_v2_2` | N5 model, Python validated | Histories and report persisted separately | history changes, contradictions, semantic document groups | durable IDs, project-wide rewrite |
| `document_report_v2_2` | Python composes identity + N5 content | **Yes, immutable by source+hash+prompt-version** | One document version's knowledge and history index | all raw quotes duplicated |
| `n5b_accumulation_patch_v2_2` | N5b model, Python validated/applied | Audit/commit log | minimal semantic integration operations | rewriting full project context |
| `project_context_v2_2` | Python after valid patch | **Yes, working until final promotion** | evolving overview, knowledge items, relations, open questions, provenance/coverage | narrative-topic identities |

**Small additive correction to the original v2.2 draft:** `LINK_ITEMS` now requires `relationship_type` and `project_context` includes an optional `knowledge_relationships[]` array. The older instructions explicitly intended typed relationships, but the earlier schema held only related IDs. New stores should initialize this array as `[]`. The `detail_patch` is also restricted to existing `details` property names/types, avoiding accidental introduction of unrelated fields. Everything else retains the established `2.2-incremental` contract name.

### Common source and ID rules

- `source_id`: stable logical source identity, registered by Python. A rename needs verified identity, not a guessed match.
- `source_version_id`: reference for the **exact bytes read**; combine `source_id` and SHA-256, not timestamp alone.
- `event_key`/`change_key`/`group_key`: model-local identifiers. Python maps accepted events/changes to persistent identifiers and verifies referenced IDs.
- `evidence_id`, `history_change_id`, `item_id`, `relationship_id`, `topic_id`: durable identities allocated/reconciled by deterministic code, not the model.
- `status`: one of `proposed`, `researched`, `prototyped`, `implemented`, `tested`, `validated` and **claim-scoped**.
- `currentness`: `current_supported`, `historical_superseded`, `contested`, `pending_revalidation` and *not* a measure of implementation maturity.
- `facet`: a knowledge category, not a publication or writing-format category.


---

## 1. N4 model response

**File:** `n4_evidence_response_v2_2.schema.json`

One target source version; all target claims and exact target-passage coverage. Validate before registering N4 events. A file may require multiple bounded N4 subcalls, combined by Python with duplicate checks and coverage union.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:pkb-narrative:v2.2:n4_evidence_response_v2_2.schema",
  "type": "object",
  "properties": {
    "claims": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "event_key": {
            "type": "string"
          },
          "title": {
            "type": "string"
          },
          "text": {
            "type": "string"
          },
          "quote": {
            "type": "string"
          },
          "source_id": {
            "type": "string"
          },
          "source_version_id": {
            "type": "string"
          },
          "source_locator": {
            "type": "string"
          },
          "passage_id": {
            "type": "string"
          },
          "origin": {
            "type": "string",
            "enum": [
              "local_project_record",
              "local_code",
              "local_test_or_result",
              "local_user_interpretation",
              "third_party_reference",
              "derived_summary"
            ]
          },
          "document_type": {
            "type": "string"
          },
          "actor": {
            "type": "string"
          },
          "time_or_version": {
            "type": "string"
          },
          "claim_scope": {
            "type": "string"
          },
          "attribution": {
            "type": "string",
            "enum": [
              "local_intent",
              "local_observation",
              "local_interpretation",
              "third_party_source",
              "user_correction"
            ]
          },
          "status": {
            "type": "string",
            "enum": [
              "proposed",
              "researched",
              "prototyped",
              "implemented",
              "tested",
              "validated"
            ]
          },
          "asserted_stage_text": {
            "anyOf": [
              {
                "type": "string"
              },
              {
                "type": "null"
              }
            ]
          },
          "status_basis": {
            "type": "string"
          },
          "privacy": {
            "type": "string",
            "enum": [
              "internal",
              "restricted",
              "unknown"
            ]
          },
          "evidence_type": {
            "type": "string",
            "enum": [
              "research_question",
              "method",
              "design_decision",
              "technical_constraint",
              "implementation",
              "test_observation",
              "failure",
              "negative_result",
              "assumption",
              "external_research_result",
              "correction",
              "supporting_configuration"
            ]
          },
          "problem_or_question": {
            "type": "string"
          },
          "technical_details": {
            "type": "string"
          },
          "reasoning": {
            "type": "string"
          },
          "inputs": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "outputs": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "assumptions": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "methods": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "alternatives": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "observations": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "limitations": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "related_claim_keys": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "confidence_note": {
            "type": "string"
          }
        },
        "required": [
          "event_key",
          "title",
          "text",
          "quote",
          "source_id",
          "source_version_id",
          "source_locator",
          "passage_id",
          "origin",
          "document_type",
          "actor",
          "time_or_version",
          "claim_scope",
          "attribution",
          "status",
          "asserted_stage_text",
          "status_basis",
          "privacy",
          "evidence_type",
          "problem_or_question",
          "technical_details",
          "reasoning",
          "inputs",
          "outputs",
          "assumptions",
          "methods",
          "alternatives",
          "observations",
          "limitations",
          "related_claim_keys",
          "confidence_note"
        ],
        "additionalProperties": false
      }
    },
    "unresolved_questions": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "question": {
            "type": "string"
          },
          "related_event_keys": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "needed_evidence": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "consequence": {
            "type": "string"
          }
        },
        "required": [
          "question",
          "related_event_keys",
          "needed_evidence",
          "consequence"
        ],
        "additionalProperties": false
      }
    },
    "extraction_notes": {
      "type": "string"
    },
    "coverage": {
      "type": "object",
      "properties": {
        "target_source_version_id": {
          "type": "string"
        },
        "processed_passage_ids": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "unprocessed_passage_ids": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "unprocessed_reasons": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "complete_for_supplied_target": {
          "type": "boolean"
        }
      },
      "required": [
        "target_source_version_id",
        "processed_passage_ids",
        "unprocessed_passage_ids",
        "unprocessed_reasons",
        "complete_for_supplied_target"
      ],
      "additionalProperties": false
    }
  },
  "required": [
    "claims",
    "unresolved_questions",
    "extraction_notes",
    "coverage"
  ],
  "additionalProperties": false
}
```

---

## 2. N5 model response

**File:** `n5_document_report_response_v2_2.schema.json`

New accepted evidence plus old evidence and source versions. The model identifies actual history and descriptive document groupings, but does not allocate immutable IDs or persist files.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:pkb-narrative:v2.2:n5_document_report_response_v2_2.schema",
  "type": "object",
  "properties": {
    "changes": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "change_key": {
            "type": "string"
          },
          "change_type": {
            "type": "string",
            "enum": [
              "new_question",
              "new_approach",
              "refined_method",
              "new_evidence",
              "implementation_progress",
              "test_result",
              "failure_observed",
              "approach_superseded",
              "decision_reversal",
              "scope_change",
              "contradiction_identified",
              "clarification"
            ]
          },
          "new_event_keys": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "existing_event_keys": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "description": {
            "type": "string"
          },
          "what_changed": {
            "type": "string"
          },
          "why_it_matters": {
            "type": "string"
          },
          "stated_reason": {
            "type": "string"
          },
          "reason_is_hypothesis": {
            "type": "boolean"
          },
          "reason_support_type": {
            "anyOf": [
              {
                "type": "string",
                "enum": [
                  "measured_result",
                  "observed_failure",
                  "broken_assumption_with_evidence",
                  "recorded_requirement_change",
                  "unconfirmed_hypothesis",
                  "unspecified"
                ]
              },
              {
                "type": "null"
              }
            ]
          },
          "evidence_ids": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "status_before": {
            "anyOf": [
              {
                "type": "string",
                "enum": [
                  "proposed",
                  "researched",
                  "prototyped",
                  "implemented",
                  "tested",
                  "validated"
                ]
              },
              {
                "type": "null"
              }
            ]
          },
          "status_after": {
            "anyOf": [
              {
                "type": "string",
                "enum": [
                  "proposed",
                  "researched",
                  "prototyped",
                  "implemented",
                  "tested",
                  "validated"
                ]
              },
              {
                "type": "null"
              }
            ]
          },
          "temporal_note": {
            "type": "string"
          },
          "limitations": {
            "type": "array",
            "items": {
              "type": "string"
            }
          }
        },
        "required": [
          "change_key",
          "change_type",
          "new_event_keys",
          "existing_event_keys",
          "description",
          "what_changed",
          "why_it_matters",
          "stated_reason",
          "reason_is_hypothesis",
          "reason_support_type",
          "evidence_ids",
          "status_before",
          "status_after",
          "temporal_note",
          "limitations"
        ],
        "additionalProperties": false
      }
    },
    "unchanged_event_keys": {
      "type": "array",
      "items": {
        "type": "string"
      }
    },
    "contradictions": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "contradiction_key": {
            "type": "string"
          },
          "claim_a_event_key": {
            "type": "string"
          },
          "claim_b_event_key": {
            "type": "string"
          },
          "evidence_ids": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "incompatibility": {
            "type": "string"
          },
          "possible_context_difference": {
            "type": "string"
          },
          "resolution_status": {
            "type": "string",
            "enum": [
              "unresolved",
              "resolved_by_evidence"
            ]
          },
          "needed_evidence": {
            "type": "array",
            "items": {
              "type": "string"
            }
          }
        },
        "required": [
          "contradiction_key",
          "claim_a_event_key",
          "claim_b_event_key",
          "evidence_ids",
          "incompatibility",
          "possible_context_difference",
          "resolution_status",
          "needed_evidence"
        ],
        "additionalProperties": false
      }
    },
    "unresolved_questions": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "question": {
            "type": "string"
          },
          "related_event_keys": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "evidence_ids": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "needed_evidence": {
            "type": "array",
            "items": {
              "type": "string"
            }
          }
        },
        "required": [
          "question",
          "related_event_keys",
          "evidence_ids",
          "needed_evidence"
        ],
        "additionalProperties": false
      }
    },
    "document_report": {
      "type": "object",
      "properties": {
        "scope_description": {
          "type": "string"
        },
        "relation_to_project": {
          "type": "string"
        },
        "supporting_evidence_ids": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "information_groups": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "group_key": {
                "type": "string"
              },
              "label": {
                "type": "string"
              },
              "facet": {
                "type": "string",
                "enum": [
                  "project_context",
                  "question_or_hypothesis",
                  "technical_mechanism",
                  "decision",
                  "implementation",
                  "experiment_or_test",
                  "observation_or_result",
                  "failure_or_limitation",
                  "research_synthesis",
                  "visual_or_interactive",
                  "supporting_record"
                ]
              },
              "summary": {
                "type": "string"
              },
              "question_or_objective": {
                "type": "string"
              },
              "context_and_constraints": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "method_or_mechanism": {
                "type": "string"
              },
              "inputs_and_outputs": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "decision_and_rationale": {
                "type": "string"
              },
              "conditions_and_parameters": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "artifacts_and_observations": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "outcomes_and_status_limits": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "open_questions": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "evidence_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              }
            },
            "required": [
              "group_key",
              "label",
              "facet",
              "summary",
              "question_or_objective",
              "context_and_constraints",
              "method_or_mechanism",
              "inputs_and_outputs",
              "decision_and_rationale",
              "conditions_and_parameters",
              "artifacts_and_observations",
              "outcomes_and_status_limits",
              "open_questions",
              "evidence_ids"
            ],
            "additionalProperties": false
          }
        },
        "history_analysis": {
          "type": "object",
          "properties": {
            "change_keys": {
              "type": "array",
              "items": {
                "type": "string"
              }
            },
            "unchanged_event_keys": {
              "type": "array",
              "items": {
                "type": "string"
              }
            },
            "contradiction_keys": {
              "type": "array",
              "items": {
                "type": "string"
              }
            },
            "unresolved_questions": {
              "type": "array",
              "items": {
                "type": "string"
              }
            },
            "previous_same_source_version_id": {
              "anyOf": [
                {
                  "type": "string"
                },
                {
                  "type": "null"
                }
              ]
            },
            "source_version_delta_note": {
              "type": "string"
            }
          },
          "required": [
            "change_keys",
            "unchanged_event_keys",
            "contradiction_keys",
            "unresolved_questions",
            "previous_same_source_version_id",
            "source_version_delta_note"
          ],
          "additionalProperties": false
        },
        "coverage": {
          "type": "object",
          "properties": {
            "n4_complete_for_supplied_passages": {
              "type": "boolean"
            },
            "unread_or_held_references": {
              "type": "array",
              "items": {
                "type": "string"
              }
            },
            "important_unknowns": {
              "type": "array",
              "items": {
                "type": "string"
              }
            },
            "ready_for_accumulation": {
              "type": "boolean"
            }
          },
          "required": [
            "n4_complete_for_supplied_passages",
            "unread_or_held_references",
            "important_unknowns",
            "ready_for_accumulation"
          ],
          "additionalProperties": false
        }
      },
      "required": [
        "scope_description",
        "relation_to_project",
        "supporting_evidence_ids",
        "information_groups",
        "history_analysis",
        "coverage"
      ],
      "additionalProperties": false
    }
  },
  "required": [
    "changes",
    "unchanged_event_keys",
    "contradictions",
    "unresolved_questions",
    "document_report"
  ],
  "additionalProperties": false
}
```

---

## 3. Persisted document report

**File:** `document_report_v2_2.schema.json`

Python attaches immutable source identity, version and prompt metadata to N5-authored semantic content. Store once per source version and compatible extraction/processing revision.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:pkb-narrative:v2.2:document_report_v2_2.schema",
  "type": "object",
  "properties": {
    "schema_version": {
      "type": "string",
      "enum": [
        "2.2-incremental"
      ]
    },
    "identity": {
      "type": "object",
      "properties": {
        "project_id": {
          "type": "string"
        },
        "source_id": {
          "type": "string"
        },
        "source_version_id": {
          "type": "string"
        },
        "content_sha256": {
          "type": "string"
        },
        "source_uri": {
          "type": "string"
        },
        "source_modified_at": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ]
        },
        "processed_at": {
          "type": "string"
        },
        "prompt_versions": {
          "type": "object",
          "properties": {
            "N4": {
              "type": "string"
            },
            "N5": {
              "type": "string"
            }
          },
          "required": [
            "N4",
            "N5"
          ],
          "additionalProperties": false
        }
      },
      "required": [
        "project_id",
        "source_id",
        "source_version_id",
        "content_sha256",
        "source_uri",
        "source_modified_at",
        "processed_at",
        "prompt_versions"
      ],
      "additionalProperties": false
    },
    "document_reading": {
      "type": "object",
      "properties": {
        "scope_description": {
          "type": "string"
        },
        "relation_to_project": {
          "type": "string"
        },
        "supporting_evidence_ids": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "information_groups": {
          "type": "array",
          "items": {
            "type": "object",
            "properties": {
              "group_key": {
                "type": "string"
              },
              "label": {
                "type": "string"
              },
              "facet": {
                "type": "string",
                "enum": [
                  "project_context",
                  "question_or_hypothesis",
                  "technical_mechanism",
                  "decision",
                  "implementation",
                  "experiment_or_test",
                  "observation_or_result",
                  "failure_or_limitation",
                  "research_synthesis",
                  "visual_or_interactive",
                  "supporting_record"
                ]
              },
              "summary": {
                "type": "string"
              },
              "question_or_objective": {
                "type": "string"
              },
              "context_and_constraints": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "method_or_mechanism": {
                "type": "string"
              },
              "inputs_and_outputs": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "decision_and_rationale": {
                "type": "string"
              },
              "conditions_and_parameters": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "artifacts_and_observations": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "outcomes_and_status_limits": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "open_questions": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "evidence_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              }
            },
            "required": [
              "group_key",
              "label",
              "facet",
              "summary",
              "question_or_objective",
              "context_and_constraints",
              "method_or_mechanism",
              "inputs_and_outputs",
              "decision_and_rationale",
              "conditions_and_parameters",
              "artifacts_and_observations",
              "outcomes_and_status_limits",
              "open_questions",
              "evidence_ids"
            ],
            "additionalProperties": false
          }
        }
      },
      "required": [
        "scope_description",
        "relation_to_project",
        "supporting_evidence_ids",
        "information_groups"
      ],
      "additionalProperties": false
    },
    "history_analysis": {
      "type": "object",
      "properties": {
        "change_keys": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "unchanged_event_keys": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "contradiction_keys": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "unresolved_questions": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "previous_same_source_version_id": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ]
        },
        "source_version_delta_note": {
          "type": "string"
        }
      },
      "required": [
        "change_keys",
        "unchanged_event_keys",
        "contradiction_keys",
        "unresolved_questions",
        "previous_same_source_version_id",
        "source_version_delta_note"
      ],
      "additionalProperties": false
    },
    "coverage": {
      "type": "object",
      "properties": {
        "n4_complete_for_supplied_passages": {
          "type": "boolean"
        },
        "unread_or_held_references": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "important_unknowns": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "ready_for_accumulation": {
          "type": "boolean"
        }
      },
      "required": [
        "n4_complete_for_supplied_passages",
        "unread_or_held_references",
        "important_unknowns",
        "ready_for_accumulation"
      ],
      "additionalProperties": false
    }
  },
  "required": [
    "schema_version",
    "identity",
    "document_reading",
    "history_analysis",
    "coverage"
  ],
  "additionalProperties": false
}
```

---

## 4. N5b patch response

**File:** `n5b_accumulation_patch_v2_2.schema.json`

N5b emits minimal supported changes; the Python patch applicator verifies referential/semantic preconditions and commits them idempotently.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:pkb-narrative:v2.2:n5b_accumulation_patch_v2_2.schema",
  "type": "object",
  "properties": {
    "source_version_id": {
      "type": "string"
    },
    "operations": {
      "type": "array",
      "items": {
        "oneOf": [
          {
            "type": "object",
            "properties": {
              "operation": {
                "const": "ADD_ITEM"
              },
              "target_item_id": {
                "anyOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "provisional_item_key": {
                "anyOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "facet": {
                "type": "string",
                "enum": [
                  "project_context",
                  "question_or_hypothesis",
                  "technical_mechanism",
                  "decision",
                  "implementation",
                  "experiment_or_test",
                  "observation_or_result",
                  "failure_or_limitation",
                  "research_synthesis",
                  "visual_or_interactive",
                  "supporting_record"
                ]
              },
              "subject_key": {
                "type": "string"
              },
              "statement": {
                "type": "string"
              },
              "detail_patch": {
                "type": "object",
                "properties": {
                  "question_or_objective": {
                    "type": "string"
                  },
                  "motivation_and_constraints": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "mechanism_or_method": {
                    "type": "string"
                  },
                  "inputs_and_outputs": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "assumptions_and_parameters": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "decisions_and_alternatives": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "implementation_artifacts": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "observations_and_results": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "limitations_and_unknowns": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "other_grounded_details": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  }
                },
                "additionalProperties": false
              },
              "evidence_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "history_change_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "related_item_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "reason": {
                "type": "string"
              }
            },
            "required": [
              "operation",
              "provisional_item_key",
              "facet",
              "subject_key",
              "statement",
              "evidence_ids"
            ],
            "additionalProperties": false
          },
          {
            "type": "object",
            "properties": {
              "operation": {
                "const": "EXTEND_ITEM"
              },
              "target_item_id": {
                "anyOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "provisional_item_key": {
                "anyOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "facet": {
                "type": "string",
                "enum": [
                  "project_context",
                  "question_or_hypothesis",
                  "technical_mechanism",
                  "decision",
                  "implementation",
                  "experiment_or_test",
                  "observation_or_result",
                  "failure_or_limitation",
                  "research_synthesis",
                  "visual_or_interactive",
                  "supporting_record"
                ]
              },
              "subject_key": {
                "type": "string"
              },
              "statement": {
                "type": "string"
              },
              "detail_patch": {
                "type": "object",
                "properties": {
                  "question_or_objective": {
                    "type": "string"
                  },
                  "motivation_and_constraints": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "mechanism_or_method": {
                    "type": "string"
                  },
                  "inputs_and_outputs": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "assumptions_and_parameters": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "decisions_and_alternatives": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "implementation_artifacts": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "observations_and_results": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "limitations_and_unknowns": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "other_grounded_details": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  }
                },
                "additionalProperties": false
              },
              "evidence_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "history_change_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "related_item_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "reason": {
                "type": "string"
              }
            },
            "required": [
              "operation",
              "target_item_id",
              "statement",
              "evidence_ids"
            ],
            "additionalProperties": false
          },
          {
            "type": "object",
            "properties": {
              "operation": {
                "const": "SUPERSEDE_ITEM"
              },
              "target_item_id": {
                "anyOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "provisional_item_key": {
                "anyOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "facet": {
                "type": "string",
                "enum": [
                  "project_context",
                  "question_or_hypothesis",
                  "technical_mechanism",
                  "decision",
                  "implementation",
                  "experiment_or_test",
                  "observation_or_result",
                  "failure_or_limitation",
                  "research_synthesis",
                  "visual_or_interactive",
                  "supporting_record"
                ]
              },
              "subject_key": {
                "type": "string"
              },
              "statement": {
                "type": "string"
              },
              "detail_patch": {
                "type": "object",
                "properties": {
                  "question_or_objective": {
                    "type": "string"
                  },
                  "motivation_and_constraints": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "mechanism_or_method": {
                    "type": "string"
                  },
                  "inputs_and_outputs": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "assumptions_and_parameters": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "decisions_and_alternatives": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "implementation_artifacts": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "observations_and_results": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "limitations_and_unknowns": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "other_grounded_details": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  }
                },
                "additionalProperties": false
              },
              "evidence_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "history_change_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "related_item_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "reason": {
                "type": "string"
              }
            },
            "required": [
              "operation",
              "target_item_id",
              "evidence_ids",
              "history_change_ids"
            ],
            "additionalProperties": false
          },
          {
            "type": "object",
            "properties": {
              "operation": {
                "const": "MARK_CONTESTED"
              },
              "target_item_id": {
                "anyOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "provisional_item_key": {
                "anyOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "facet": {
                "type": "string",
                "enum": [
                  "project_context",
                  "question_or_hypothesis",
                  "technical_mechanism",
                  "decision",
                  "implementation",
                  "experiment_or_test",
                  "observation_or_result",
                  "failure_or_limitation",
                  "research_synthesis",
                  "visual_or_interactive",
                  "supporting_record"
                ]
              },
              "subject_key": {
                "type": "string"
              },
              "statement": {
                "type": "string"
              },
              "detail_patch": {
                "type": "object",
                "properties": {
                  "question_or_objective": {
                    "type": "string"
                  },
                  "motivation_and_constraints": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "mechanism_or_method": {
                    "type": "string"
                  },
                  "inputs_and_outputs": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "assumptions_and_parameters": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "decisions_and_alternatives": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "implementation_artifacts": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "observations_and_results": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "limitations_and_unknowns": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "other_grounded_details": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  }
                },
                "additionalProperties": false
              },
              "evidence_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "history_change_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "related_item_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "reason": {
                "type": "string"
              }
            },
            "required": [
              "operation",
              "target_item_id",
              "evidence_ids",
              "history_change_ids"
            ],
            "additionalProperties": false
          },
          {
            "type": "object",
            "properties": {
              "operation": {
                "const": "LINK_ITEMS"
              },
              "target_item_id": {
                "anyOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "provisional_item_key": {
                "anyOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "facet": {
                "type": "string",
                "enum": [
                  "project_context",
                  "question_or_hypothesis",
                  "technical_mechanism",
                  "decision",
                  "implementation",
                  "experiment_or_test",
                  "observation_or_result",
                  "failure_or_limitation",
                  "research_synthesis",
                  "visual_or_interactive",
                  "supporting_record"
                ]
              },
              "subject_key": {
                "type": "string"
              },
              "statement": {
                "type": "string"
              },
              "detail_patch": {
                "type": "object",
                "properties": {
                  "question_or_objective": {
                    "type": "string"
                  },
                  "motivation_and_constraints": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "mechanism_or_method": {
                    "type": "string"
                  },
                  "inputs_and_outputs": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "assumptions_and_parameters": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "decisions_and_alternatives": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "implementation_artifacts": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "observations_and_results": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "limitations_and_unknowns": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "other_grounded_details": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  }
                },
                "additionalProperties": false
              },
              "evidence_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "history_change_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "related_item_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "reason": {
                "type": "string"
              },
              "relationship_type": {
                "type": "string",
                "enum": [
                  "depends_on",
                  "evaluates",
                  "alternative_to",
                  "supersedes",
                  "implements",
                  "tests",
                  "explains",
                  "related_to"
                ]
              }
            },
            "required": [
              "operation",
              "target_item_id",
              "related_item_ids",
              "evidence_ids",
              "relationship_type"
            ],
            "additionalProperties": false
          },
          {
            "type": "object",
            "properties": {
              "operation": {
                "const": "ADD_OPEN_QUESTION"
              },
              "target_item_id": {
                "anyOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "provisional_item_key": {
                "anyOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "facet": {
                "type": "string",
                "enum": [
                  "project_context",
                  "question_or_hypothesis",
                  "technical_mechanism",
                  "decision",
                  "implementation",
                  "experiment_or_test",
                  "observation_or_result",
                  "failure_or_limitation",
                  "research_synthesis",
                  "visual_or_interactive",
                  "supporting_record"
                ]
              },
              "subject_key": {
                "type": "string"
              },
              "statement": {
                "type": "string"
              },
              "detail_patch": {
                "type": "object",
                "properties": {
                  "question_or_objective": {
                    "type": "string"
                  },
                  "motivation_and_constraints": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "mechanism_or_method": {
                    "type": "string"
                  },
                  "inputs_and_outputs": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "assumptions_and_parameters": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "decisions_and_alternatives": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "implementation_artifacts": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "observations_and_results": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "limitations_and_unknowns": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "other_grounded_details": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  }
                },
                "additionalProperties": false
              },
              "evidence_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "history_change_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "related_item_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "reason": {
                "type": "string"
              }
            },
            "required": [
              "operation",
              "statement",
              "evidence_ids"
            ],
            "additionalProperties": false
          },
          {
            "type": "object",
            "properties": {
              "operation": {
                "const": "NO_OP"
              },
              "target_item_id": {
                "anyOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "provisional_item_key": {
                "anyOf": [
                  {
                    "type": "string"
                  },
                  {
                    "type": "null"
                  }
                ]
              },
              "facet": {
                "type": "string",
                "enum": [
                  "project_context",
                  "question_or_hypothesis",
                  "technical_mechanism",
                  "decision",
                  "implementation",
                  "experiment_or_test",
                  "observation_or_result",
                  "failure_or_limitation",
                  "research_synthesis",
                  "visual_or_interactive",
                  "supporting_record"
                ]
              },
              "subject_key": {
                "type": "string"
              },
              "statement": {
                "type": "string"
              },
              "detail_patch": {
                "type": "object",
                "properties": {
                  "question_or_objective": {
                    "type": "string"
                  },
                  "motivation_and_constraints": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "mechanism_or_method": {
                    "type": "string"
                  },
                  "inputs_and_outputs": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "assumptions_and_parameters": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "decisions_and_alternatives": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "implementation_artifacts": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "observations_and_results": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "limitations_and_unknowns": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  },
                  "other_grounded_details": {
                    "type": "array",
                    "items": {
                      "type": "string"
                    }
                  }
                },
                "additionalProperties": false
              },
              "evidence_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "history_change_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "related_item_ids": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "reason": {
                "type": "string"
              }
            },
            "required": [
              "operation",
              "reason"
            ],
            "additionalProperties": false
          }
        ]
      }
    },
    "overview_patch": {
      "type": "object",
      "properties": {
        "replace_summary": {
          "anyOf": [
            {
              "type": "string"
            },
            {
              "type": "null"
            }
          ]
        },
        "supporting_evidence_ids": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "reason": {
          "type": "string"
        }
      },
      "required": [
        "replace_summary",
        "supporting_evidence_ids",
        "reason"
      ],
      "additionalProperties": false
    },
    "unresolved_integration_questions": {
      "type": "array",
      "items": {
        "type": "string"
      }
    },
    "consumed_document_group_keys": {
      "type": "array",
      "items": {
        "type": "string"
      }
    },
    "coverage_note": {
      "type": "string"
    }
  },
  "required": [
    "source_version_id",
    "operations",
    "overview_patch",
    "unresolved_integration_questions",
    "consumed_document_group_keys",
    "coverage_note"
  ],
  "additionalProperties": false
}
```

---

## 5. Persisted accumulated project context

**File:** `project_context_v2_2.schema.json`

Python-generated evolving knowledge index based on accepted N5b operations. A current context is not a collection of final topics, and is not the direct evidence for final N7 citations.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:pkb-narrative:v2.2:project_context_v2_2.schema",
  "type": "object",
  "properties": {
    "schema_version": {
      "type": "string",
      "enum": [
        "2.2-incremental"
      ]
    },
    "project_id": {
      "type": "string"
    },
    "context_revision": {
      "type": "integer",
      "minimum": 0
    },
    "overview": {
      "type": "object",
      "properties": {
        "summary": {
          "type": "string"
        },
        "evidence_ids": {
          "type": "array",
          "items": {
            "type": "string"
          }
        },
        "coverage_note": {
          "type": "string"
        }
      },
      "required": [
        "summary",
        "evidence_ids",
        "coverage_note"
      ],
      "additionalProperties": false
    },
    "knowledge_items": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "item_id": {
            "type": "string"
          },
          "facet": {
            "type": "string",
            "enum": [
              "project_context",
              "question_or_hypothesis",
              "technical_mechanism",
              "decision",
              "implementation",
              "experiment_or_test",
              "observation_or_result",
              "failure_or_limitation",
              "research_synthesis",
              "visual_or_interactive",
              "supporting_record"
            ]
          },
          "subject_key": {
            "type": "string"
          },
          "current_statement": {
            "type": "string"
          },
          "current_evidence_ids": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "details": {
            "type": "object",
            "properties": {
              "question_or_objective": {
                "type": "string"
              },
              "motivation_and_constraints": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "mechanism_or_method": {
                "type": "string"
              },
              "inputs_and_outputs": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "assumptions_and_parameters": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "decisions_and_alternatives": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "implementation_artifacts": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "observations_and_results": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "limitations_and_unknowns": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              },
              "other_grounded_details": {
                "type": "array",
                "items": {
                  "type": "string"
                }
              }
            },
            "required": [
              "question_or_objective",
              "motivation_and_constraints",
              "mechanism_or_method",
              "inputs_and_outputs",
              "assumptions_and_parameters",
              "decisions_and_alternatives",
              "implementation_artifacts",
              "observations_and_results",
              "limitations_and_unknowns",
              "other_grounded_details"
            ],
            "additionalProperties": false
          },
          "claim_stages": {
            "type": "array",
            "items": {
              "type": "object",
              "properties": {
                "evidence_id": {
                  "type": "string"
                },
                "status": {
                  "type": "string",
                  "enum": [
                    "proposed",
                    "researched",
                    "prototyped",
                    "implemented",
                    "tested",
                    "validated"
                  ]
                },
                "scope": {
                  "type": "string"
                }
              },
              "required": [
                "evidence_id",
                "status",
                "scope"
              ],
              "additionalProperties": false
            }
          },
          "history_change_ids": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "source_version_ids": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "currentness": {
            "type": "string",
            "enum": [
              "current_supported",
              "historical_superseded",
              "contested",
              "pending_revalidation"
            ]
          },
          "related_item_ids": {
            "type": "array",
            "items": {
              "type": "string"
            }
          }
        },
        "required": [
          "item_id",
          "facet",
          "subject_key",
          "current_statement",
          "current_evidence_ids",
          "details",
          "claim_stages",
          "history_change_ids",
          "source_version_ids",
          "currentness",
          "related_item_ids"
        ],
        "additionalProperties": false
      }
    },
    "open_questions": {
      "type": "array",
      "items": {
        "type": "string"
      }
    },
    "history_change_ids": {
      "type": "array",
      "items": {
        "type": "string"
      }
    },
    "processed_source_version_ids": {
      "type": "array",
      "items": {
        "type": "string"
      }
    },
    "held_or_unprocessed_sources": {
      "type": "array",
      "items": {
        "type": "string"
      }
    },
    "integration_history": {
      "type": "array",
      "items": {
        "type": "string"
      }
    },
    "knowledge_relationships": {
      "type": "array",
      "description": "Typed relationships between existing knowledge items; Python allocates relationship IDs and derives the related_item_ids index.",
      "items": {
        "type": "object",
        "properties": {
          "relationship_id": {
            "type": "string"
          },
          "from_item_id": {
            "type": "string"
          },
          "to_item_id": {
            "type": "string"
          },
          "relationship_type": {
            "type": "string",
            "enum": [
              "depends_on",
              "evaluates",
              "alternative_to",
              "supersedes",
              "implements",
              "tests",
              "explains",
              "related_to"
            ]
          },
          "evidence_ids": {
            "type": "array",
            "items": {
              "type": "string"
            }
          },
          "history_change_ids": {
            "type": "array",
            "items": {
              "type": "string"
            }
          }
        },
        "required": [
          "relationship_id",
          "from_item_id",
          "to_item_id",
          "relationship_type",
          "evidence_ids",
          "history_change_ids"
        ],
        "additionalProperties": false
      }
    }
  },
  "required": [
    "schema_version",
    "project_id",
    "context_revision",
    "overview",
    "knowledge_items",
    "open_questions",
    "history_change_ids",
    "processed_source_version_ids",
    "held_or_unprocessed_sources",
    "integration_history"
  ],
  "additionalProperties": false
}
```

---

## Mechanical and semantic validation separation

A schema can establish that an ID is a string, not that it names a real source; that a quote field exists, not that the quote is verbatim; and that a status is one of six labels, not that the evidence supports that stage. The Python implementation must enforce these semantic invariants **before any persistent commit**. It must also disallow extraneous publication-related fields even in permissive storage extensions, ensure `NO_OP` is not mixed with substantive changes, verify `SUPERSEDE_ITEM` and `MARK_CONTESTED` against N5 references, and prevent the typed relationship graph from referring to unknown item IDs.

## Example outputs

See the supplementary usage guide for a complete synthetic source-to-topic flow. This document carries the authoritative full schemas, not unverified imaginary factual claims. Machine-readable `.json` schemas are included as separate files so Cursor can load and test them without extracting Markdown fences.
