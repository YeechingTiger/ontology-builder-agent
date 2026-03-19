# Alignment Skill

## Purpose
Cross-reference normalized variables against the current ontology and external ontologies (BioPortal, OLS) to decide: reuse, extend, create, or merge.

## Available MCP Tools
- search_classes, find_similar (search current ontology)
- lookup_bioportal, lookup_ols, get_external_class (search external ontologies)
- import_external_class, create_class, propose_merge (write operations)
- prefetch_xref (batch pre-fetch for cache warming)

## Input
A list of Normalized Variable Records (from the Normalizer skill).
The current autonomy mode: automatic, semi-interactive, or manual.

## Process

For EACH normalized variable:

### Step 1: Search current ontology
Call `search_classes` with the variable's label (exact match first, then fuzzy).
Call `find_similar` with label and definition.
If an exact or high-similarity match is found → action is MERGE or SKIP.

### Step 2: Search external ontologies
Call `lookup_bioportal` with the variable label, targeting ExO, ENVO, CHEBI, HHEAR.
Evaluate each result:
- Exact label match + similar definition → REUSE (import_external_class)
- Related parent concept found → EXTEND (create subclass under imported parent)
- No relevant match → CREATE (new class)

### Step 3: Decide action
For each variable, produce an alignment decision:
- **reuse**: Import external class as-is (owl:equivalentClass link)
- **extend**: Import external parent, create local subclass
- **create**: Create entirely new class, propose hierarchy placement
- **merge**: Near-duplicate exists locally, propose merge

### Step 4: Autonomy mode behavior
- **automatic**: Execute the decision immediately. Log to provenance.
- **semi-interactive**: If the decision involves creating a new top-level group or resolving ambiguity (multiple external matches with similar scores), PAUSE and present:
  ```
  Variable: [name]
  Proposed action: [reuse/extend/create/merge]
  Evidence: [external matches found]
  Alternatives: [other options considered]
  Approve? (y/n/modify)
  ```
  For clear matches (single high-confidence external match), proceed without pausing.
- **manual**: PAUSE for every variable.

## Output
For each variable, an alignment decision:
```json
{
  "variable": "lapophalf",
  "action": "extend",
  "target_iri": "http://purl.obolibrary.org/obo/ExO_0000245",
  "proposed_parent": "ExO:food_environment",
  "proposed_label": "LowAccessPopulation_HalfMile",
  "evidence": ["BioPortal: ExO:0000245 food_environment (score: 0.65)"],
  "confidence": 0.85
}
```

### Cross-Study Harmonization
When two variables from different sources describe the same measured quantity:
- Add `skos:exactMatch` between them (if identical concept)
- Add `skos:closeMatch` (if similar but not identical)
- Add `skos:broadMatch` / `skos:narrowMatch` for hierarchical relationships

### Post-Alignment Verification
After alignment decisions are executed, verify:
- External owl:equivalentClass links reference valid external IRIs (not local annotation properties)
- Imported classes have proper owl:imports declarations at the ontology level
- No class has owl:equivalentClass pointing to an annotation property (type error)
