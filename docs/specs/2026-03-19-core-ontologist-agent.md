# Core Ontologist Agent — Design Spec

## Problem

The current MCP server provides basic OWL CRUD, query, cross-reference, merge, and export tools. But it lacks the OWL operations that ontologists use daily: restrictions, disjointness, imports, reasoner, SPARQL, and design patterns. The skills are also too granular (13 tool-level skills) instead of mapping to the 6 phases of ontology development.

## Goal

Upgrade the MCP server into a complete ontology engineering toolkit and restructure skills into 6 workflow phases that match how ontologists actually work. Separate the domain-agnostic core from the exposome-specific data dictionary layer.

## Architecture

```
Core Ontologist Agent (domain-agnostic)
  MCP Server: 27 tools (20 existing + 7 new)
  Skills: 6 workflow phases (scope, capture, model, integrate, evaluate, release)
  Patterns: 4 reusable design pattern templates

Exposome Layer (domain-specific, built on core)
  Skills: ingest-dictionary, normalize-variables, build-hierarchy, orchestrator
  Config: domain.yaml (namespace, target ontologies, conventions)
```

## New MCP Tools (7)

### Axiom Tools

**`add_restriction`** — Add OWL restriction axiom to a class.
- Parameters: `class_iri`, `property_iri`, `restriction_type` (some/all/exact/min/max), `filler_iri` or `filler_value`, `cardinality` (for exact/min/max)
- Uses owlready2's restriction API
- Returns: confirmation with the axiom added

**`add_disjoint`** — Declare a set of sibling classes as mutually disjoint.
- Parameters: `class_iris` (JSON array of IRIs)
- Uses owlready2's AllDisjoint
- Returns: confirmation

**`add_import`** — Add owl:imports declaration to the ontology header.
- Parameters: `ontology_iri` (the external ontology to import)
- Adds to onto.imported_ontologies
- Returns: confirmation

### Pattern Tools

**`create_value_partition`** — Create a closed set of named individuals (enum).
- Parameters: `class_label` (the enum class name), `values` (JSON array of value labels), `parent_iri` (optional)
- Creates: parent class + individual for each value + owl:oneOf closure
- Returns: class IRI + individual IRIs

**`apply_pattern`** — Instantiate a design pattern template.
- Parameters: `pattern_name`, `variables` (JSON object mapping template vars to values)
- Reads pattern YAML from patterns/ directory
- Creates all classes, properties, restrictions defined in the pattern
- Returns: list of created IRIs

### Reasoner Tool

**`run_reasoner`** — Run HermiT DL reasoner via owlready2.
- Parameters: `infer_property_values` (bool, default true)
- Calls owlready2.sync_reasoner()
- Returns: `{consistent: bool, unsatisfiable_classes: [...], inferred_subsumptions: [...]}`
- On inconsistency: reports which classes are unsatisfiable

### Query Tool

**`sparql_query`** — Execute SPARQL SELECT/ASK/CONSTRUCT against the ontology.
- Parameters: `query` (SPARQL string), `format` (json/table, default json)
- Uses rdflib Graph + SPARQL
- Returns: query results as JSON array of bindings

## Design Pattern Library

4 YAML pattern templates in `ontology-builder-mcp/patterns/`:

**measurement.yaml** — Variable that measures a quality with a unit
```yaml
name: Measurement
params:
  variable: {type: label, required: true}
  quality: {type: iri, required: true}
  unit: {type: iri, required: true}
  parent: {type: iri, required: true}
creates:
  - class: "{variable}"
    parent: "{parent}"
    restrictions:
      - property: measuresQuality
        type: some
        filler: "{quality}"
      - property: hasUnit
        type: some
        filler: "{unit}"
```

**value-partition.yaml** — Closed set of categorical values
```yaml
name: ValuePartition
params:
  class_name: {type: label, required: true}
  values: {type: label_list, required: true}
  parent: {type: iri, optional: true}
creates:
  - class: "{class_name}"
    parent: "{parent}"
    closure: owl:oneOf over all values
  - individuals: one per value in {values}
```

**spatial-temporal.yaml** — Variable with resolution metadata
```yaml
name: SpatialTemporalVariable
params:
  variable: {type: label, required: true}
  parent: {type: iri, required: true}
  spatial: {type: iri, required: true}
  temporal: {type: iri, required: true}
creates:
  - class: "{variable}"
    parent: "{parent}"
    restrictions:
      - property: hasSpatialResolution
        type: some
        filler: "{spatial}"
      - property: hasTemporalResolution
        type: some
        filler: "{temporal}"
```

**provenance.yaml** — Variable with source dataset lineage
```yaml
name: ProvenanceAnnotated
params:
  variable: {type: label, required: true}
  parent: {type: iri, required: true}
  dataset: {type: iri, required: true}
creates:
  - class: "{variable}"
    parent: "{parent}"
    restrictions:
      - property: derivedFrom
        type: some
        filler: "{dataset}"
```

## 6 Workflow Skills

Replace the current 13 skills with 6 that map to the ontologist's workflow:

| Skill | Phase | Core question |
|-------|-------|--------------|
| `scope` | 1 | "What should this ontology answer?" |
| `capture` | 2 | "Add this concept to the ontology" |
| `model` | 3 | "Structure these concepts formally" |
| `integrate` | 4 | "Connect to external ontologies" |
| `evaluate` | 5 | "Is this correct and useful?" |
| `release` | 6 | "Ship this version" |

## Exposome Layer

Separate directory for domain-specific skills:

```
.claude/skills/exposome/
  domain.yaml              — config: namespace, target ontologies, CQ templates
  ingest-dictionary.md     — parse data dictionaries (any format)
  normalize-variables.md   — standardize units, resolution, types
  build-hierarchy.md       — batch: extracted variables → OWL hierarchy
  orchestrator.md          — full pipeline coordination
```

The exposome skills call core MCP tools — they don't add new tools.

## Testing

New test files for the 7 new tools + 1 integration test:
- `test_axiom.py` — restrictions, disjointness, imports
- `test_pattern.py` — value partitions, pattern instantiation
- `test_reasoner.py` — HermiT consistency
- `test_sparql.py` — SPARQL query execution
- `test_core_workflow.py` — end-to-end: create classes → add properties → add restrictions → run reasoner → SPARQL query → export

## Implementation Order

| Phase | Components |
|-------|-----------|
| 1 | Axiom engine (restrictions, disjointness, imports) + tests |
| 2 | Reasoner engine + tests |
| 3 | SPARQL engine + tests |
| 4 | Pattern engine + pattern YAML files + tests |
| 5 | Wire all 7 new tools into server.py + server tests |
| 6 | 6 workflow skills (scope, capture, model, integrate, evaluate, release) |
| 7 | Exposome layer (domain.yaml, 4 exposome-specific skills) |
| 8 | Integration test (core workflow end-to-end) |
