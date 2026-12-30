# PKB_Narrative v2.2 — Incremental Processing Handoff

Use together with the **final converged v2.1 prompt library** for Shared Context and N6/N7/N8/N9 final topic rules.

## Three main Markdown downloads

1. `PKB_Narrative_v2_2_New_Node_Prompts.md` — complete copy-ready N4, N5 and N5b prompts; shared/N6/N7/N8 addenda.
2. `PKB_Narrative_v2_2_JSON_Structures.md` — all five full JSON Schema definitions, ownership and field contracts.
3. `PKB_Narrative_v2_2_JSON_Usage_and_Handoff_Guide.md` — per-field usage, accumulation rules, persistence, error handling, worked synthetic example and tests.

Also included: standalone copies of each new prompt; five machine-readable `.schema.json` contracts; and five schema-validated synthetic `.example.json` fixtures.

### Integration note

The initial v2.2 design discussed typed knowledge-item relationships but did not persist the relationship type. This handoff adds `relationship_type` (required for `LINK_ITEMS`), an optional `knowledge_relationships` array in stored project context, and restricts `detail_patch` to approved keys/types. The existing `2.2-incremental` version label remains; treat this handoff as the first implementation contract. The **final v2.1 narrative topic format is not changed**.

### Hard rule

N4 extracts; N5 interprets one file and its history; N5b proposes context updates; Python performs writes; N6 chooses topics. No downstream publication scoring or ungrounded status upgrades.
