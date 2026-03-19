# Validate Ontology

## Purpose
Run consistency checks on the ontology: find orphans, check namespace hygiene, verify annotation completeness, and flag structural problems.

## When to Use
- User asks to validate, check, or audit the ontology
- Before exporting (can also be invoked by export-ontology skill)
- After a batch of additions to check for errors
- User asks "are there any problems with the ontology?"

## Input
No required input. Optionally:
- **scope** (optional): Which checks to run. If not specified, run all checks.
  - `all` (default)
  - `annotations` — annotation completeness only
  - `structure` — hierarchy and orphan checks only
  - `namespaces` — namespace hygiene only
  - `consistency` — OWL logical consistency only

## Process

### Check 1: OWL Consistency
Call `validate_ontology` to run the server-side consistency checker.
Report any OWL reasoning errors (unsatisfiable classes, contradictions).

### Check 2: Annotation Completeness
For each class, verify required annotations are present:
- `rdfs:label` — REQUIRED
- `skos:definition` — REQUIRED
- `dcterms:created` — REQUIRED

Flag classes missing any required annotation.

Also check "should have" annotations and report what percentage of classes have:
- `dcterms:source`
- `spaceo:originalName`
- `spaceo:confidence`
- `spaceo:approvalMethod`

### Check 3: Namespace Hygiene
Check that no local properties shadow standard vocabularies:
- Is `skos:definition` using the correct IRI `http://www.w3.org/2004/02/skos/core#definition`? (Not a local property with the same name)
- Is `dcterms:source` using `http://purl.org/dc/terms/source`?
- Do any `owl:equivalentClass` axioms point to annotation properties? (This is a type error)
- Do any `owl:equivalentClass` axioms point to local classes instead of external IRIs?

### Check 4: Structural Checks
- **Orphan classes**: Classes with no parent other than `owl:Thing`. Report them.
- **Empty branches**: Parent classes with no children (may be intentional, flag for review).
- **Duplicate labels**: Two classes with the same `rdfs:label`. These are likely errors.
- **Missing IRI pattern**: IRIs that don't follow the project namespace convention.

### Check 5: Datatype Checks
- All `dcterms:created` values use `xsd:dateTime` (not `xsd:string`)
- All `spaceo:confidence` values use `xsd:decimal` (not `xsd:string`)
- No numeric values stored as bare strings

### Check 6: External Link Validity
For classes with `owl:equivalentClass` or `rdfs:seeAlso` pointing to external IRIs:
- Verify the external IRI is resolvable (if network is available)
- Verify `owl:imports` declarations at the ontology level exist for any imported ontologies

## Output Format

Produce a structured validation report:
```
Validation Report — [timestamp]

OWL Consistency: PASS / FAIL
  [List any errors]

Annotation Completeness:
  Required annotations:
    - rdfs:label: [N]/[Total] classes (100%)
    - skos:definition: [N]/[Total] classes ([%])
    - dcterms:created: [N]/[Total] classes ([%])
  Missing required annotations:
    - [class IRI]: missing skos:definition
    ...

Namespace Hygiene: PASS / WARNINGS
  [List any issues]

Structural Issues:
  Orphan classes ([count]): [list of IRIs]
  Duplicate labels ([count]): [list]
  ...

Datatype Issues: PASS / FAIL
  [List any violations]

Overall: PASS / [N] ERRORS / [M] WARNINGS
```

If all checks pass, report: "Validation passed. No issues found."
If errors are found, suggest remediation steps for each category.

## Available MCP Tools
- `validate_ontology` — server-side OWL consistency check
- `get_stats` — ontology-level statistics and annotation coverage
- `get_hierarchy` — inspect class tree for structural checks
- `search_classes` — check for duplicate labels
- `get_class` — inspect individual class annotations
