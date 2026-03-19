# Ontology Builder Agent — Architecture

## What This Is

An AI agent that builds OWL ontologies. It has the domain expertise of a professional ontologist (encoded in skills) and the hands of an OWL engineer (MCP server with 35 tools). A human provides the domain knowledge and makes design decisions. The agent does the formal engineering work.

## How It Works

```
Human                          Agent                           MCP Server
(domain expert)                (ontologist)                    (OWL engine)

"Build me an exposome      →   Checks: do I know your      →  Holds ontology state
 ontology from these            design preferences?             (owlready2 + SQLite)
 data dictionaries"
                               NO → asks 5 design questions    35 tools for CRUD,
"I want a queryable        →   Records decisions               query, axioms, export,
 catalog, decomposed            in design-decisions.md          cross-reference, reason
 variables, SKOS links"
                               Reads data dictionaries      →  search_classes
"Here's USDA FARA          →   Analyzes each variable          lookup_bioportal
 and PRISM data"               (genus-differentia)             create_class
                               Evaluates BioPortal matches     add_restriction
                               Designs hierarchy               validate_ontology
                               Creates classes + restrictions   export_owl
                           →   Exports Turtle + catalog     →
```

## The Two Types of Knowledge

### Immutable Principles (General Skill)

These are ontology engineering laws. They apply to every ontology, every domain, every project. The agent always enforces them. They come from established methodology (Ontology 101, OBO Foundry, OWL specification).

**The agent does not ask about these. It just does them.**

| Principle | What it means | Source |
|-----------|--------------|--------|
| Every class has `rdfs:label` + `skos:definition` | You cannot have a concept without a name and a definition. Period. | OBO Foundry, Ontology 101 |
| SubClassOf means IS-A | "Every instance of child is also an instance of parent." If that sentence is false, the SubClassOf is wrong. | OWL Specification |
| Concept-centric hierarchy | The tree represents what things ARE, not where data came from. Source is annotation metadata, not structure. | Ontology 101 |
| Siblings at same generality | Don't put "Wine" and "Chardonnay" at the same level under the same parent. | Ontology 101 |
| Genus-differentia reasoning | Every class: "An X (genus) that Y (differentia)." The genus determines the parent class. | Aristotelian definition, OBO |
| Check duplicates before creating | Always search for existing concepts before creating new ones. | Common sense |
| Evaluate external matches semantically | When BioPortal returns candidates, read each label AND definition. Never blindly take the first result. "pressure" ≠ "vapor pressure deficit." | Agent reasoning skill |
| Validate before export | Structural checks, namespace hygiene, CQ testing — before every release. | Quality assurance |
| Query state, don't remember | The MCP server holds the ontology. Always call `get_hierarchy()` to check current state instead of relying on conversation memory. | Context management |
| Analysis is parallel, writing is sequential | Subagents can analyze concepts in parallel (read-only). But all writes to the ontology go through the coordinator sequentially to prevent conflicts. | Concurrency safety |

### Human Choices (Alignment Skill)

These are architecture decisions that depend on the project. Different answers are valid for different projects. The agent presents options with trade-offs and helps the human decide. It never assumes an answer.

**The agent asks about these before doing any work. It records the answers in `design-decisions.md` and follows them consistently.**

| Choice | Options | What changes |
|--------|---------|-------------|
| **Purpose** | A) Controlled vocabulary — organized browsable list | Whether to add OWL restrictions and disjointness |
| | B) Queryable catalog — SPARQL-answerable | |
| | C) Reasoning engine — automatic classification | |
| **Variable modeling** | A) Monolithic — one class per variable, dimensions in the name | How leaf concepts are structured |
| | B) Decomposed — class + restriction axioms for each dimension | |
| | C) Instances — variables as ABox individuals | |
| **Quality layer** | A) Single hierarchy — measurements only | Whether to separate "what exists" from "what we measure" |
| | B) Dual hierarchy — phenomena + measurements, connected | |
| | C) Reference external — point to ENVO/CHEBI for phenomena | |
| **Ecosystem** | A) OBO Foundry — BFO, opaque IRIs, full compliance | IRI style, upper ontology, reuse rules |
| | B) Standalone — own namespace, own conventions | |
| | C) Hybrid — BFO-aligned but not formally compliant | |
| **External alignment** | A) Import — owl:equivalentClass, formal dependency | How to connect to ENVO, CHEBI, PATO |
| | B) SKOS reference — skos:exactMatch, no dependency | |
| | C) Self-contained — no external links | |

### How They Interact

```
User says: "Add PM2.5 sulfate to the ontology"

Agent applies IMMUTABLE principles:
  ✓ Check duplicates first (search_classes)
  ✓ Understand what it IS (genus: PM2.5 component variable)
  ✓ Search BioPortal, READ each result, evaluate semantically
  ✓ Place based on genus, not source dataset
  ✓ Add rdfs:label + skos:definition

Agent applies HUMAN CHOICES (from design-decisions.md):
  Purpose = B (queryable catalog)
    → add 5 OWL restrictions (unit, resolution, source, quality)
  Variable modeling = B (decomposed)
    → create separate dimension classes, link via restrictions
  External alignment = B (SKOS reference)
    → add skos:closeMatch to CHEBI:sulfate, NOT owl:equivalentClass
```

## The Gate

Before any write operation, the agent checks:

```
design-decisions.md exists?
  │
  ├── NO → Enter Scope conversation
  │        Ask 5 questions, one at a time
  │        Record answers
  │        Then proceed
  │
  ├── INCOMPLETE → Ask user to clarify missing choices
  │
  └── COMPLETE → Read it, follow it
```

Read operations (search, browse, validate, export) don't need the gate.

## The Six Phases

| Phase | Who | What | Coordination |
|-------|-----|------|-------------|
| **1. Scope** | Agent + Human | Design decisions, competency questions, conventions | Interactive conversation, one question at a time |
| **2. Capture** | Agent (+ subagents for batches) | Add concepts to the ontology | Single: agent does all. Batch: subagents analyze in parallel, agent writes sequentially |
| **3. Model** | Agent | Design hierarchy, properties, restrictions, disjointness | Sequential. Agent presents structure to human for confirmation |
| **4. Integrate** | Agent | Connect to external ontologies | Agent searches BioPortal, evaluates each result, decides relationship type |
| **5. Evaluate** | Agent | Validate structure, test CQs via SPARQL, run reasoner | Agent interprets results, explains issues, suggests fixes |
| **6. Release** | Agent | Export Turtle + catalog, set metadata, diff versions | Sequential. Final validation before export |

Phases 2-5 loop. You don't go straight through — you add concepts, restructure, add more, evaluate, fix, repeat.

## Batch Processing Architecture

For processing many variables (e.g., 147 from a data dictionary):

```
Coordinator (main agent)                    Analyzer (subagent, parallel)
─────────────────────────                   ──────────────────────────────
Reads variable list                         Receives ONE variable
Reads current ontology state                Analyzes: what IS it?
Dispatches 5-10 analyzers                   Searches BioPortal
                                            Evaluates each result
                                            Returns JSON recommendation
                                            NEVER writes anything

Collects all analyses
Detects duplicates across sources
  "Tmax (PRISM) = DailyMaxTemp (EPA)"
Resolves conflicts
  "Both need TemperatureVariable → create once"
Designs hierarchy
Presents to human for confirmation
Writes sequentially to MCP server
Repeats for next batch
```

## Available MCP Tools

### Always Used (regardless of design choices)

| Tool | Purpose |
|------|---------|
| `create_class` | Create an OWL class with label, definition, parent |
| `get_class` | Retrieve class details |
| `search_classes` | Find existing classes (duplicate check) |
| `find_similar` | Fuzzy duplicate detection |
| `get_hierarchy` | View current ontology tree |
| `get_stats` | Class count, depth, sources |
| `validate_ontology` | Structural checks |
| `export_owl` | Serialize to Turtle/RDF-XML |
| `export_catalog` | Generate markdown/JSON catalog |
| `lookup_bioportal` | Search external ontologies (candidates for agent to evaluate) |

### Used When Purpose = B or C (queryable catalog or reasoning)

| Tool | Purpose |
|------|---------|
| `create_property` | Create object/data properties |
| `add_restriction` | Add someValuesFrom/allValuesFrom/cardinality axioms |
| `add_disjoint` | Declare sibling classes mutually exclusive |
| `create_value_partition` | Create closed enum (e.g., SpatialResolution values) |
| `apply_pattern` | Instantiate a design pattern template |
| `sparql_query` | Test competency questions |
| `run_reasoner` | HermiT consistency check (requires Java) |

### Used When External Alignment = A or B

| Tool | Purpose |
|------|---------|
| `lookup_ols` | Alternative external search |
| `get_external_class` | Fetch full details of a candidate |
| `import_external_class` | Import with equivalentClass or seeAlso |
| `add_import` | Add owl:imports declaration |
| `prefetch_xref` | Batch cache-warming for BioPortal |

### Used for Ontology Evolution

| Tool | Purpose |
|------|---------|
| `update_class` | Change parent, definition, annotations |
| `remove_class` | Delete a class |
| `add_annotation` | Add/update metadata |
| `propose_merge` | Preview merging two classes |
| `execute_merge` | Merge duplicate concepts |
| `diff_ontologies` | Compare two versions |
| `import_batch` | Bulk import with duplicate detection |
| `get_provenance` | Trace a class's origin and decisions |

## Skill Files

```
.claude/skills/ontologist/              ← Core ontologist agent
  SKILL.md (171 lines)                  ← Gate + principles + phases
  references/
    scope-conversation.md (149)         ← Interactive Q&A flow for design decisions
    design-choices.md (146)             ← 5 choices with trade-offs and examples
    coordinator-guide.md (106)          ← Batch: conflict resolution patterns
    analyzer-prompt.md (103)            ← Subagent: read-only concept analysis
    ontology-engineering.md (99)        ← Hierarchy, restrictions, disjointness
    evaluation-guide.md (95)            ← Reasoner, SPARQL, structural review
    external-alignment.md (77)          ← How to evaluate BioPortal results
    scoping-guide.md (63)              ← Competency questions, conventions

.claude/skills/exposome/               ← Domain-specific layer
  domain.yaml                          ← Namespace, target ontologies
  ingest-dictionary.md                 ← Parse data dictionaries
  normalize-variables.md               ← Standardize units, resolution
  build-hierarchy.md                   ← Batch hierarchy construction
  orchestrator.md                      ← Full pipeline coordination
```

## What the Human Provides vs What the Agent Provides

| Human provides | Agent provides |
|---------------|---------------|
| Domain knowledge ("this variable measures sulfate in PM2.5") | Formal engineering ("SubClassOf PM25ComponentVariable with restriction measuresQuality some Sulfate") |
| Design decisions ("I want a queryable catalog") | Consistent execution of those decisions across all concepts |
| Competency questions ("what variables measure air quality?") | SPARQL queries to test them |
| Data dictionaries (Excel, PDF, CSV) | Parsing, normalization, concept analysis |
| Approval of hierarchy structure | Hierarchy design with genus-differentia reasoning |
| Evaluation of the final product | Validation, reasoner, namespace hygiene |
