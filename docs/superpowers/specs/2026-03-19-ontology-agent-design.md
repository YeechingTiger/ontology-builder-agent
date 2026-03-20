# Ontology Agent — Design Spec

**Date:** 2026-03-19
**Replaces:** `.claude/skills/ontologist/` (monolithic skill)
**Status:** Draft

## Problem

The current ontologist is a single Claude skill (SKILL.md) that mixes orchestration, ingestion, and engineering in one prompt. It has no persistence across sessions, no parallelism, exhausts the context window on large concept sets, and is coupled to the exposome/data-dictionary use case.

## Goals

1. **Domain-agnostic** — builds any OWL ontology, from any input, for any domain
2. **Input-agnostic** — conversation, data dictionaries, existing OWL files, documents, schemas
3. **Resumable** — all state on disk; sessions can be interrupted and continued
4. **Independent units of work** — sub-agents handle self-contained tasks, dispatched sequentially (true parallelism is a future optimization via multiple Agent calls in one message)
5. **Semi-autonomous** — routine decisions automatic, ambiguous ones surfaced to human
6. **Fully auditable** — every decision logged with reasoning, timestamps, confidence

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                  ORCHESTRATOR SKILL                   │
│  (state machine, dispatches sub-agents, single writer)│
├─────────────────────────────────────────────────────┤
│                                                       │
│  Stage 1: INGEST                                      │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐              │
│  │ Ingester │ │ Ingester │ │ Ingester │  (parallel)  │
│  │ DataDict │ │ Convo    │ │ OWL file │              │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘              │
│       └─────────┬───┘───────────┘                     │
│                 ▼                                      │
│         workspace/concepts.yaml  (merged IR)          │
│                                                       │
│  Stage 2: ENGINEER                                    │
│  ┌────────────────────────────────────┐               │
│  │ Pass 1: Scaffold                   │               │
│  │  Orchestrator clusters concepts    │               │
│  │  Dispatches grouper agent          │               │
│  │  Merges into draft hierarchy       │               │
│  │  → Human reviews scaffold          │               │
│  └────────────┬───────────────────────┘               │
│               ▼                                       │
│  ┌────────────────────────────────────┐               │
│  │ Pass 2: Refine                     │               │
│  │  Dispatches evaluator agents       │               │
│  │  (per subtree, parallel)           │               │
│  │  Each: BioPortal + placement       │               │
│  │  Returns recommendations           │               │
│  │  Orchestrator resolves + writes    │               │
│  │  → Human reviews edge cases        │               │
│  └────────────┬───────────────────────┘               │
│               ▼                                       │
│         workspace/decisions.yaml  (full provenance)   │
│                                                       │
│  Stage 3: EMIT                                        │
│  Validate → Export OWL → Export Catalog → Report       │
│                                                       │
└─────────────────────────────────────────────────────┘
         │
    references/            (KEPT — design-choices, external-alignment)
         │
    16 MCP tools           (KEPT — unchanged)
         │
    Engine layer           (KEPT — store, query, axiom, xref, export...)
```

**Key principles:**
- One orchestrator skill, multiple sub-agent prompt templates
- Sub-agents are read-only analysts; orchestrator is the single writer (enforced by prompt instruction — sub-agents inherit full tool access but are instructed not to write; the orchestrator verifies ontology state before/after each sub-agent dispatch)
- All state on disk (concepts.yaml, decisions.yaml, status.yaml)
- Domain-agnostic — no hardcoded ontology names, namespaces, or categories
- Two human checkpoints: after scaffold, and for ambiguous decisions during refinement
- Sub-agents communicate results via staging files in `workspace/staging/`, not by writing to canonical files directly

## File Protocols

Three YAML files in `workspace/` manage all pipeline state.

### concepts.yaml — Intermediate Representation

```yaml
schema_version: 1

meta:
  created: 2026-03-19T10:00:00Z
  sources:
    - type: data_dictionary       # data_dictionary | owl_file | conversation | document | schema
      name: "PRISM Climate Data"
      path: "/path/to/prism.xlsx"
    - type: conversation
      name: "User-provided concepts"

concepts:
  - id: c001
    label: "Daily Maximum Temperature"
    definition: "Highest air temperature recorded in a 24-hour period"
    source: "PRISM Climate Data"
    original_id: "tmax"                    # raw identifier from source (optional)
    status: raw                            # raw → grouped → placed → created
    last_updated: 2026-03-19T10:00:00Z
    processed_by: null                     # {agent_type, agent_id} when processed
    hints:
      category: "Climate"                  # broad domain category (optional)
      related_terms: ["air temperature"]   # synonyms or related labels (optional)
      suggested_parent: null               # ingester's best guess (optional)
      unit: null                           # measurement unit if known (optional)
      resolution: null                     # spatial/temporal resolution (optional)
```

Concepts move through statuses: `raw` → `grouped` → `placed` → `created`. The orchestrator updates this file as work progresses. Each concept tracks `last_updated` and `processed_by` for resumability — the orchestrator can identify which concepts still need work without scanning decisions.yaml.

### decisions.yaml — Full Provenance Log

Action vocabulary: `place`, `regroup`, `rename`, `external_match_accepted`, `external_match_rejected`, `restructure`, `property_added`, `restriction_added`, `disjoint_added`, `merge`, `remove`.

```yaml
schema_version: 1

decisions:
  - id: d001
    timestamp: 2026-03-19T10:05:00Z
    concept_id: c001
    phase: scaffold          # scaffold | refine | restructure
    action: place
    detail:
      parent: "TemperatureVariable"
      reasoning: "A Daily Maximum Temperature is a TemperatureVariable (genus) that captures the daily maximum (differentia)"
      alternatives_considered:
        - parent: "ClimateVariable"
          rejected_because: "Too broad — skips the TemperatureVariable grouping level"

  - id: d002
    timestamp: 2026-03-19T10:06:00Z
    concept_id: c001
    phase: refine
    action: external_match_rejected
    detail:
      candidate_iri: "PATO:0000146"
      candidate_label: "temperature"
      candidate_definition: "A physical quality of thermal energy"
      verdict: reject
      reasoning: "PATO term is the quality itself, ours is a measurement variable. Different ontological category."

  - id: d003
    timestamp: 2026-03-19T10:06:30Z
    concept_id: c001
    phase: refine
    action: external_match_accepted
    detail:
      candidate_iri: "ENVO:01001860"
      candidate_label: "air temperature"
      match_type: closeMatch
      reasoning: "ENVO term is the environmental property. Our variable measures this property. closeMatch, not exactMatch."
```

### status.yaml — Pipeline Progress

```yaml
schema_version: 1

pipeline:
  stage: engineer           # scope | ingest | engineer | emit | done
  pass: 2                   # 1 (scaffold) or 2 (refine)
  started: 2026-03-19T10:00:00Z
  last_updated: 2026-03-19T10:06:30Z

scope:                      # tracks scope progress for resumability
  completed_questions:       # list of completed question IDs (not a count)
    - purpose
    - consumer
    - ecosystem
    - variable_modeling
    - external_alignment
  competency_questions_done: true

progress:
  total_concepts: 150
  grouped: 150
  placed: 87
  created: 62

subtrees:                   # per-subtree tracking for REFINE stage
  - root: "TemperatureVariable"
    concept_count: 12
    status: completed       # pending | in_progress | completed | failed
    evaluator_run: 2026-03-19T10:05:00Z
  - root: "PrecipitationVariable"
    concept_count: 8
    status: in_progress
  - root: "PM25Component"
    concept_count: 15
    status: pending

pending_reviews:            # decisions surfaced for human
  - concept_id: c045
    question: "PM2.5 Organic Carbon — under PM25Component or CarbonCompound?"
    options: [PM25Component, CarbonCompound]
    recommendation: PM25Component
    confidence: 0.6

design_decisions: "../design-decisions.md"  # relative to workspace/
```

When a session resumes, the orchestrator reads `status.yaml`, sees where it left off, and continues. SCOPE is a first-class state — if the session dies mid-scope, it resumes from the next unanswered design question.

### workspace/staging/ — Sub-Agent Output Directory

Sub-agents write their results to `workspace/staging/{agent-type}-{id}.yaml`. The orchestrator reads staging files, validates them, and merges into the canonical YAML files. This is the inter-agent communication protocol — sub-agents never write to concepts.yaml, decisions.yaml, or status.yaml directly.

**Staging lifecycle:** After the orchestrator successfully merges a staging file into the canonical files, it deletes the staging file. On resume, any remaining staging files are stale from a previous failed run — the orchestrator re-dispatches for those subsets rather than re-processing stale output.

## Sub-Agent Templates

Four types of sub-agents, each with a focused role.

### 1. Ingester Agent

**Dispatched by:** Orchestrator, once per input source (sequentially or via parallel Agent calls)
**Input:** A source file/description + the concepts.yaml schema
**Output:** Writes YAML fragment to `workspace/staging/ingester-{source-id}.yaml`
**Tools available:** All tools inherited; prompt instructs to use only Read, Glob, Grep, Bash (for file parsing) and Write (for staging output). No MCP ontology tools.

Role: Extract concepts from a source into the standard YAML format. Do NOT make ontological decisions or design hierarchy. Just extract what's there.

Different variants for different input types:
- `ingester-datadict.md` — data dictionaries (Excel, CSV)
- `ingester-owl.md` — existing OWL/RDF files
- `ingester-conversation.md` — dialogue with domain expert
- `ingester-document.md` — unstructured text (papers, protocols)

### 2. Grouper Agent

**Dispatched by:** Orchestrator; one for small sets (< 50 concepts), multiple for larger sets (one per pre-cluster)
**Input:** Concepts to group + design decisions
**Output:** Writes hierarchy tree to `workspace/staging/grouper-{id}.yaml`
**Tools available:** All tools inherited; prompt instructs to use only MCP read tools (get_hierarchy, search_classes) and Write (for staging output). No MCP write tools.

Role: Cluster raw concepts into semantic groups. Propose a hierarchy tree with grouping classes and leaf placement. For each grouping class, state the genus-differentia justification. Flag concepts that don't fit cleanly.

Follows immutable principles:
- SubClassOf means IS-A
- Siblings at same generality level
- Concept-centric (source is annotation, not structure)

### 3. Evaluator Agent

**Dispatched by:** Orchestrator, one per subtree in pass 2 (sequentially or via parallel Agent calls)
**Input:** Assigned subtree + full hierarchy context (read-only) + design decisions + external-alignment.md
**Output:** Writes recommendations to `workspace/staging/evaluator-{subtree-root}.yaml`
**Tools available:** All tools inherited; prompt instructs to use only MCP read tools (get_hierarchy, get_class, search_classes) + `lookup_bioportal` + Write (for staging output). No MCP write tools.

Per-concept protocol:
1. Check duplicates via `search_classes`
2. Search external ontologies via `lookup_bioportal`
3. Evaluate each result per external-alignment.md criteria
4. Confirm placement via genus-differentia against siblings
5. Produce recommendation: {action, parent, definition, external_matches, confidence}

Flags for human review if confidence < 0.7. Describes needed restructuring but does NOT restructure.

### 4. Validator Agent

**Dispatched by:** Orchestrator, during emit stage
**Input:** The built ontology + competency questions (with SPARQL translations) from design-decisions.md
**Output:** Writes validation report to `workspace/staging/validator-report.yaml`
**Tools available:** All tools inherited; prompt instructs to use only `validate_ontology`, `sparql_query`, `run_reasoner` + Write (for staging output). No MCP write tools.

Runs:
1. `validate_ontology` — structural errors and warnings
2. `sparql_query` — test each competency question (SPARQL translations are stored in design-decisions.md alongside natural language CQs; the orchestrator ensures these are written during SCOPE)
3. `run_reasoner` — consistency check (if axioms present)

Classifies each issue as BLOCKER, WARNING, or INFO.

## Orchestrator State Machine

```
START
  │
  ▼
CHECK_GATE ──── design-decisions.md missing? ──→ SCOPE (ask 5 questions)
  │                                                │
  │ ◄──────────────────────────────────────────────┘
  ▼
CHECK_RESUME ── status.yaml exists? ──→ Resume from last state
  │
  │ (fresh start)
  ▼
INGEST
  │  Dispatch ingester agents (parallel, one per source)
  │  Merge outputs into concepts.yaml
  │  Present summary to human: "Found N concepts from M sources"
  ▼
SCAFFOLD (Pass 1)
  │  Dispatch grouper agent
  │  Merge into draft hierarchy
  │  ★ HUMAN CHECKPOINT: "Here's the proposed hierarchy. Approve/revise?"
  ▼
REFINE (Pass 2)
  │  Assign subtrees to evaluator agents (parallel)
  │  Collect recommendations
  │  Resolve cross-group conflicts
  │  ★ HUMAN CHECKPOINT: surface low-confidence decisions
  │  Write to ontology sequentially via MCP
  ▼
MODEL (conditional)
  │  Skip if Purpose = A (vocabulary)
  │  Add properties, restrictions, disjointness per design decisions
  ▼
VALIDATE
  │  Dispatch validator agent
  │  ★ HUMAN CHECKPOINT if blockers found
  │  Loop back to REFINE if structural issues
  ▼
EMIT
  │  export_owl + export_catalog
  │  Generate final provenance report from decisions.yaml
  ▼
DONE
```

**MODEL stage detail:** When Purpose = B (queryable catalog) or C (reasoning engine), the orchestrator handles MODEL directly (no sub-agent). It iterates through placed concepts and adds properties, restrictions, and disjointness per the design decisions. This is sequential write-heavy work best done by the orchestrator itself. For v1, Purpose = A (vocabulary) is the primary target; MODEL for B/C will be specified in a follow-up design.

**Resumability:** At every state transition, the orchestrator writes to `status.yaml`. If the session dies, the next invocation reads `status.yaml` and picks up where it left off.

**Human checkpoints (3):**
1. After scaffold — review the proposed hierarchy
2. During refine — review ambiguous placements (confidence < 0.7)
3. After validate — review blockers before export

Everything between checkpoints runs without asking.

## Work Distribution

### Pass 1 (Scaffold): Group by Category

The orchestrator clusters raw concepts by semantic affinity — concepts that will likely be siblings. Uses hints from concepts.yaml when available, otherwise reads all labels/definitions and groups them in one pass.

Each group goes to the grouper agent (or parallel grouper agents for large sets) to propose a subtree.

### Pass 2 (Refine): Group by Subtree

After the scaffold is approved, the orchestrator assigns subtrees to evaluator agents:
- Each evaluator gets its assigned subtree + read-only view of the full hierarchy
- Concepts that are siblings stay together (ensures naming/placement consistency)
- Small subtrees can be combined into one agent

**Sub-agents read. Only the orchestrator writes.** This prevents conflicts and ensures consistency.

## Codebase Changes

### New Files

```
.claude/skills/
  ontology-agent/                    # replaces ontologist/
    SKILL.md                         # orchestrator state machine
    references/
      design-choices.md              # KEPT from ontologist/references/
      external-alignment.md          # KEPT from ontologist/references/
    agents/
      ingester-datadict.md           # ingest from data dictionary
      ingester-owl.md                # ingest from existing OWL file
      ingester-conversation.md       # ingest from dialogue
      ingester-document.md           # ingest from unstructured text
      grouper.md                     # pass 1 hierarchy designer
      evaluator.md                   # pass 2 BioPortal + placement
      validator.md                   # quality checker
```

### Removed

```
.claude/skills/
  ontologist/SKILL.md                # replaced by ontology-agent/SKILL.md
  exposome/                          # decoupled; becomes example config
    domain.yaml
    ingest-dictionary.md
    normalize-variables.md
    build-hierarchy.md
    orchestrator.md
```

### Unchanged

```
ontology-builder-mcp/               # entire MCP server + engine
  server.py                          # 16 tools, no changes
  engine/                            # all 8 modules, no changes
  models/
  patterns/
  tests/                             # existing tests still pass
  config.yaml
```

### Summary

| Category | Count |
|----------|-------|
| New files | 11 (1 skill + 7 agent templates + 3 workspace schemas) |
| Moved files | 2 (reference docs) |
| Removed files | 7 (old ontologist + exposome skills) |
| Unchanged | Everything in ontology-builder-mcp/ |

## Immutable Principles (Carried Forward)

These apply regardless of domain, input, or design decisions:

- Every class has `rdfs:label` + `skos:definition`. No exceptions.
- SubClassOf means IS-A. "Every instance of child is also an instance of parent."
- Hierarchy is concept-centric. Source is annotation (`dcterms:source`), never structure.
- Siblings at same generality level.
- Genus-differentia for placement. "An X (genus) that Y (differentia)."
- Check duplicates before creating.
- Evaluate external matches semantically (read label AND definition).
- Validate before export.
- Query state, don't remember (always call MCP tools to check current state).
- Sub-agents read, orchestrator writes.

## Design Decisions Framework (Carried Forward)

The 5 design choices from `design-choices.md` remain unchanged:

1. **Purpose** — vocabulary / queryable catalog / reasoning engine
2. **Primary consumer** — humans / SPARQL / reasoners / other ontologies / APIs
3. **Ecosystem** — OBO Foundry / Schema.org / standalone / hybrid
4. **Variable modeling** — monolithic / decomposed / instances
5. **External alignment** — maximum reuse / SKOS reference / self-contained

The gate pattern is preserved: the orchestrator checks for `design-decisions.md` before any write operation.

During SCOPE, competency questions should include SPARQL translations so the Validator agent can test them mechanically.

## Error Handling and Graceful Degradation

- **Sub-agent failure:** If an ingester or evaluator fails mid-run, its staging file is partial or absent. The orchestrator detects this and re-dispatches for the failed subset only.
- **BioPortal unavailable:** Evaluator logs the failure in its staging output and proceeds without external alignment. The orchestrator marks affected concepts as `external_alignment: skipped` in decisions.yaml. Not a blocker.
- **Partial writes:** The orchestrator checkpoints after each batch of MCP writes (updating status.yaml with concept statuses). Rollback means re-running from the last checkpoint — individual MCP tool calls are not undoable.
- **Reasoner inconsistency:** The Validator flags it as BLOCKER. The orchestrator presents the problematic axioms to the human and pauses. Does not auto-fix.
- **Ingester low confidence:** If an ingester cannot parse a source reliably, it writes what it can and flags uncertain concepts with `confidence: low` in the staging file. The orchestrator surfaces these to the human before proceeding.

## MCP Server: One Required Change

The current `server.py` hardcodes `http://spacescans.org/ontology/spaceo#` as the ontology IRI (line 33). For domain-agnosticism, this must come from `config.yaml` or from the workspace's `design-decisions.md`. This is the only change needed in the MCP server.

## Constraints and Non-Goals

- **v1 targets Purpose = A (vocabulary).** MODEL stage for Purpose B/C is deferred.
- **No web UI.** The agent runs in Claude Code via skills and MCP tools.
- **Sub-agent tool restriction is prompt-level, not enforced.** Sub-agents inherit full tool access. The orchestrator verifies ontology state (via `get_hierarchy`) before and after each sub-agent dispatch to detect unauthorized writes.
- **Sequential dispatch is the default.** Multiple Agent calls in one message can provide parallelism where supported, but the architecture does not depend on it.
