# Evaluation Guide

How to validate that an ontology is correct, consistent, and useful. Don't just run tools and report numbers — interpret the results and explain what needs fixing.

## Structural Validation

Call `validate_ontology`. Then READ the results:

**Errors** must be fixed. Explain what each means.
**Warnings** need interpretation:
- "Orphan class: SpatialResolution" — this is a standalone enum, probably fine
- "Orphan class: PM25" — a variable without a parent? This IS a problem
- "No definition on X" — every class needs a definition, fix this

Don't just say "0 errors, 5 warnings." Explain which matter.

## Hierarchy Review

Call `get_hierarchy` and look at it critically:

**Dataset-centric branches?** Any class named after a dataset (PRISM_Variables, FARA_Variables) is wrong. Source is annotation metadata, not hierarchy structure.

**Too flat?** Any parent with >15 direct children needs sub-grouping. The FARA food access variables should be grouped by distance threshold and demographic, not listed flat.

**Too deep?** More than 5-6 levels usually means over-nesting.

**Singleton groups?** A parent with exactly 1 child is usually unnecessary — collapse it.

**Missing intermediates?** If 20 temperature variables sit directly under ClimateVariable, there should be a TemperatureVariable intermediate.

## Competency Question Testing

This is the most important validation step. Each CQ from the scoping phase becomes a SPARQL query:

```sparql
# CQ: "What variables measure air quality at census-tract level?"
SELECT ?var ?label WHERE {
  ?var rdfs:subClassOf* spaceo:AirQualityVariable .
  ?var rdfs:label ?label .
}
```

Execute with `sparql_query`. If the query returns wrong or empty results:
1. Diagnose: Is the class missing? Wrong parent? Missing restriction?
2. Explain what needs to change
3. Fix it (or propose the fix to the user)

A CQ that can't be answered means the ontology is incomplete for its purpose.

## Cross-Reference Audit

Check that external links are semantically correct:

```sparql
SELECT ?local ?label ?external WHERE {
  ?local owl:equivalentClass ?external .
  ?local rdfs:label ?label .
}
```

For each equivalentClass link, verify:
- Is the external IRI pointing to the right concept? (Not an annotation property)
- Is equivalentClass the right relationship? (Should it be skos:closeMatch instead?)
- Does the external ontology define the same thing we mean?

## Namespace Hygiene

Export to Turtle (temp file) and verify:
- `@prefix skos:` and `@prefix dcterms:` present?
- Annotations use standard IRIs (skos:definition, not spaceo:skos_definition)?
- Dates use `xsd:dateTime`?
- Ontology header has `dcterms:title`, `owl:versionInfo`?

## Reasoner Check

If OWL restrictions and disjointness axioms are present, call `run_reasoner`:
- **Consistent:** Good. Check for unexpected inferred subsumptions.
- **Unsatisfiable classes:** Contradictory axioms — explain which axioms conflict and how to fix.
- **Java not available:** Note this limitation, proceed with structural validation.

## Summary Format

Present a structured assessment:
```
✓ Structure: 0 errors, 2 warnings (both benign orphan enums)
✓ Hierarchy: concept-centric, 4 levels, balanced
✓ CQ1 passes: found 8 air quality vars at tract level
✗ CQ2 fails: "variables from PRISM" returns 0 — missing dcterms:source
✓ Cross-refs: 5 equivalentClass links, all valid
✓ Namespaces: standard IRIs, proper datatypes
⊘ Reasoner: skipped (no Java)

To fix:
1. Add dcterms:source "PRISM" to Solclear, Soltrans, Soltotal
```
