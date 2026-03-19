# Ontology Orchestrator

## Purpose
Top-level coordinator for building or extending an ontology from data dictionaries. Coordinates the Layer 1 and Layer 2 skills in sequence. Domain-agnostic.

## When to Use
- User wants to run the full pipeline end-to-end: parse a data dictionary → normalize → build hierarchy → export
- User wants to extend an existing ontology with a new data source
- User asks to "build the ontology from [file]"

For individual operations (add one concept, search, export only), use the Layer 1 skills directly.

## Available Workflows

### Workflow A: Build from Data Dictionaries
Parse one or more data dictionary files into a new or extended ontology.

**Steps:**
1. Ask user for:
   - List of data dictionary files or URLs (at least one required)
   - Autonomy mode: `automatic` | `semi-interactive` | `manual`

2. For each data dictionary source:
   a. Run `ingest-dictionary` skill → produces raw extraction records
   b. If status is `"failed"` or 0 variables extracted: halt for this source, ask user to skip or retry
   c. Filter by confidence: reject < 0.5, flag 0.5–0.8 for review
   d. Run `normalize-variables` skill → produces normalized records
   e. Proceed to hierarchy building

3. Run `build-hierarchy` skill on all normalized records → creates OWL classes
4. After all sources processed:
   - Run `validate-ontology` skill
   - Verify namespace hygiene and ontology metadata
   - Run `export-ontology` skill (Turtle + Markdown catalog by default)
   - Report summary

### Workflow B: Extend Existing Ontology
Add variables from a new source to an existing ontology loaded in the MCP server.

**Steps:**
1. Confirm the existing ontology is loaded (call `get_stats` to check current class count)
2. Ask user for the new data dictionary file/URL and autonomy mode
3. Run the same pipeline as Workflow A step 2
4. After processing:
   - Call `diff_ontologies` to show what changed
   - Run `validate-ontology` and `export-ontology`

### Workflow C: Manual Concept Addition
Add individual concepts interactively, one at a time.

For each concept the user provides, invoke the `add-concept` skill.
This workflow has no batching — each concept is handled independently.

## Autonomy Mode Behavior

| Mode | Behavior |
|---|---|
| `automatic` | Execute all decisions without pausing; log to `provenance.jsonl` |
| `semi-interactive` | Pause at domain grouping decisions and ambiguous external alignments |
| `manual` | Pause before every class creation for explicit user approval |

## Error Recovery

- **BioPortal/OLS unavailable**: log a warning, proceed with local-only alignment (no external cross-referencing for this run)
- **Parser fails**: halt for that source; ask user: skip this source and continue, or abort the pipeline?
- **Validation fails after a batch**: report errors; the MCP server handles rollback; ask user to fix and retry, or export anyway with known issues

## Provenance Tracking (automatic mode)
Write a JSONL file (`provenance.jsonl`) alongside the export with one entry per decision:
```json
{
  "timestamp": "2026-03-18T10:30:00Z",
  "variable": "variableName",
  "action": "extend",
  "target": "ExO:0000245",
  "evidence": ["BioPortal match: 0.65"],
  "approved_by": "automatic"
}
```

## Skills Invoked

| Step | Skill |
|---|---|
| Parse data dictionaries | `ingest-dictionary` |
| Normalize variables | `normalize-variables` |
| Build OWL hierarchy | `build-hierarchy` |
| Add individual concept | `add-concept` |
| Validate ontology | `validate-ontology` |
| Export ontology | `export-ontology` |
| Search for existing classes | `search-ontology` |
| Cross-reference external terms | `cross-reference` |

## Available MCP Tools
All tools from the ontology-builder MCP server are available. The orchestrator primarily delegates to skills, but may directly call:
- `get_stats` — check current ontology state
- `diff_ontologies` — show changes after extension
- `validate_ontology` — final consistency check
- `export_owl`, `export_catalog` — produce output files
