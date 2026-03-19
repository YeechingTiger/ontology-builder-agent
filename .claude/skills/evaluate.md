# Evaluate — Validate and Test the Ontology

## Purpose
Verify the ontology is correct (logically consistent, structurally sound) and useful (answers competency questions). YOU run checks, READ the results, and REASON about what needs fixing. Don't just report numbers — interpret them.

## When to Use
- After modeling or integration, before release
- User says "is this correct?", "validate", "test the ontology"
- Periodically during development to catch drift

## Process

### Step 1: Structural Validation

Call `validate_ontology`. READ the results:
- **Errors:** Must be fixed before proceeding. Explain what each error means and suggest a fix.
- **Warnings:** Review each one. Not all warnings are problems:
  - "Orphan class: SpatialResolution" — expected if it's a standalone enum, not an error
  - "Orphan class: PM25" — unexpected, this variable should have a parent. Fix it.
  - "Class X has no definition" — this IS a problem. Every class needs a definition.

Don't just say "0 errors, 5 warnings". Explain which warnings matter and which are benign.

### Step 2: Hierarchy Review

Call `get_hierarchy` and `get_stats`. Look at the tree critically:

**Check for dataset-centric structure:**
- Are there classes named after datasets? (PRISM_Variables, FARA_Variables) → wrong
- Are same-domain variables from different sources in separate branches? → wrong
- Source should be in `dcterms:source` annotation, not in hierarchy

**Check for structural problems:**
- Count children per group. >15 children → too flat, needs sub-grouping
- Check depth. >5 levels → might be over-nested
- Look for singleton groups (1 child under a parent) → unnecessary intermediate

**Check for completeness:**
- Are all top-level domains represented that should be?
- Are there variables that don't fit into any group? Where should they go?

Present the hierarchy to the user with your analysis.

### Step 3: Competency Question Testing

This is the most important evaluation step. The ontology was built to answer specific questions. Test them.

For each competency question, write a SPARQL query and execute it with `sparql_query`:

```
CQ: "What variables measure air quality at census-tract level?"
SPARQL:
  SELECT ?var ?label WHERE {
    ?var rdfs:subClassOf* spaceo:AirQualityVariable .
    ?var rdfs:label ?label .
    ?var spaceo:hasSpatialResolution spaceo:CensusTract .
  }
Expected: Should return PM2.5 variables at tract level
```

If a CQ fails (returns empty or wrong results):
- Diagnose WHY: Missing class? Missing restriction? Wrong hierarchy placement?
- Suggest the specific fix
- Don't just say "CQ failed" — explain what's missing in the ontology

### Step 4: Cross-Reference Audit

Check that external links are semantically correct:

Call `sparql_query`:
```sparql
SELECT ?local ?label ?external WHERE {
  ?local owl:equivalentClass ?external .
  ?local rdfs:label ?label .
}
```

For each equivalentClass link, VERIFY it makes sense:
- Is the external IRI pointing to the right concept?
- Is equivalentClass the right relationship, or should it be skos:closeMatch?
- Are there any links to annotation properties (bug from owlready2 serialization)?

### Step 5: Namespace Hygiene

Call `export_owl` to Turtle (temp file) and check:
- Does it have `@prefix skos:`, `@prefix dcterms:`?
- Are annotations using standard IRIs (skos:definition, not spaceo:skos_definition)?
- Are dates using xsd:dateTime?
- Does the ontology header have dcterms:title, owl:versionInfo?

### Step 6: Reasoner Check (if applicable)

Call `run_reasoner` if the ontology has restrictions and disjointness axioms.

Interpret the results:
- **Consistent:** Good. Check for unexpected inferred subsumptions.
- **Unsatisfiable classes:** A class that can have no instances. This means contradictory axioms. Explain which axioms conflict.
- **Java not available:** Note this limitation, but structural validation (Steps 1-5) still catches most issues.

### Step 7: Summary and Recommendations

Present a structured assessment:

```
Evaluation Summary:
  ✓ Structural validation: 0 errors, 3 warnings (2 benign, 1 needs fix)
  ✓ Hierarchy: concept-centric, 4 levels, no dataset-centric branches
  ✓ CQ1 passes: found 8 air quality variables at tract level
  ✗ CQ2 fails: "variables from PRISM" returns 0 — missing dcterms:source on 3 classes
  ✓ Cross-references: 5 equivalentClass links, all semantically valid
  ✓ Namespace hygiene: standard IRIs, proper datatypes
  ⊘ Reasoner: skipped (Java not available)

Issues to fix:
  1. Add dcterms:source "PRISM" to Solclear, Soltrans, Soltotal (they're missing it)
  2. Move "GroupQuartersFlag" from FoodAccess to AdministrativeFields
```

## Available MCP Tools
- `validate_ontology` — structural checks (orphans, missing labels)
- `get_hierarchy`, `get_stats`, `get_children` — review structure
- `sparql_query` — test competency questions
- `export_owl` — produce Turtle for namespace inspection
- `run_reasoner` — DL reasoner consistency check
- `get_class` — inspect specific classes
- `find_similar` — check for remaining duplicates
