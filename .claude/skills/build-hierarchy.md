# Build Hierarchy

## Purpose
Organize a set of normalized concepts into an OWL class hierarchy. Groups concepts by domain, creates intermediate classes, and adds all required annotations. Works for any domain — not tied to a specific subject area.

## When to Use
- After `normalize-variables` produces a normalized record set
- User wants to batch-add many concepts at once
- User provides a list of concepts and wants them organized into a hierarchy

## Input
- **records** (required): A JSON array of normalized `VariableExtractionRecord` objects (output from `normalize-variables`)
- **autonomy_mode** (optional, default: `semi-interactive`): Controls how much the user is asked to approve decisions
  - `automatic` — execute all decisions without pausing; log to provenance
  - `semi-interactive` — pause at grouping decisions and ambiguous alignments
  - `manual` — pause before every class creation

## Process

### Step 1: Group concepts into domains
Analyze all records and group them into logical domains based on:
- Semantic similarity of descriptions
- Common source datasets (variables from the same source often share a domain)
- Results from external ontology lookups (variables with the same external parent class → same domain)

Propose domain groups with suggested names (generic, domain-agnostic examples):
- `PhysicalEnvironment`, `ChemicalExposure`, `SocialContext`, `HealthOutcome`, `BiologicalProcess`

In `semi-interactive` or `manual` mode: present the proposed groups and ask the user to confirm, rename, or reorganize before proceeding.

In `automatic` mode: proceed with the proposed groups and log the decision.

### Step 2: Cross-reference external ontologies (batch)
Call `prefetch_xref` with all variable labels to warm the BioPortal cache.

For each concept, call `lookup_bioportal` and `lookup_ols`.

For each external match, decide the alignment action:
- **reuse**: Exact label + similar definition → import external class (owl:equivalentClass)
- **extend**: Related parent concept found → create local subclass under imported parent
- **create**: No relevant match → new independent class, with rdfs:seeAlso if loosely related

In `semi-interactive` mode: pause when multiple external matches have similar scores (ambiguous alignment). Present options:
```
Variable: [name]
Proposed action: [reuse/extend/create]
Evidence: [external matches found]
Alternatives: [other options]
Approve? (y/n/modify)
```

In `automatic` mode: take the highest-confidence match; log the decision to provenance.

### Step 3: Build hierarchy top-down
For each domain group, build the tree from root to leaves:

1. Create or find the top-level domain class:
   - Call `search_classes` to check if it already exists
   - If not: call `create_class` to create it with a definition and `dcterms:created`

2. Create intermediate classes as needed:
   - Group related concepts within the domain (e.g., all air quality variables under an `AirQuality` class)
   - Create intermediates before leaves

3. For each leaf concept, create the class:
   - For `reuse` alignment: call `import_external_class`, add `owl:equivalentClass`
   - For `extend` alignment: import the external parent, then `create_class` as its subclass
   - For `create` alignment: call `create_class` directly

Set all required annotations on every class created:
- `rdfs:label` — canonical display name
- `skos:definition` — human-readable definition
- `dcterms:source` — source dataset
- `dcterms:created` — current timestamp (xsd:dateTime)
- `spaceo:originalName` — original variable name from dictionary
- `spaceo:confidence` — extraction confidence (xsd:decimal)
- `spaceo:approvalMethod` — one of: automatic, human_approved, human_modified
- Plus any applicable: `spaceo:unit`, `spaceo:spatialResolution`, `spaceo:temporalResolution`

### Step 4: Add disjointness axioms
For each set of sibling classes under the same parent, add `owl:AllDisjointClasses` axioms.
This ensures logical consistency in reasoning.

### Step 5: Cross-study harmonization
When two concepts from different source datasets describe the same measured quantity:
- Add `skos:exactMatch` (identical concept)
- Add `skos:closeMatch` (similar but not identical)
- Add `skos:broadMatch` / `skos:narrowMatch` for hierarchical relationships

### Step 6: Validate after each domain batch
After completing each domain group, call `validate_ontology`.
- If validation returns errors: report and halt; orchestrator or user handles recovery
- If warnings only: log and continue

### Namespace Requirements
The Turtle export MUST use standard namespace prefixes:
```turtle
@prefix skos:    <http://www.w3.org/2004/02/skos/core#> .
@prefix dcterms: <http://purl.org/dc/terms/> .
@prefix spaceo:  <http://spacescans.org/ontology/spaceo#> .
@prefix owl:     <http://www.w3.org/2002/07/owl#> .
```

Never create local annotation properties that shadow standard IRIs (e.g., do not create a local `skos_definition` — use `skos:definition` directly).

### XSD Datatype Rules
- Dates: use `xsd:dateTime`, not `xsd:string`
- Confidence values: use `xsd:decimal`, not `xsd:string`
- Counts: use `xsd:integer` where applicable

### Ontology Metadata
Before finalizing, ensure the ontology declaration has:
- `dcterms:title`
- `dcterms:description`
- `owl:versionInfo`
- `dcterms:created` (xsd:dateTime)

## Provenance Logging (automatic mode)
Write a JSONL entry for each decision:
```json
{"timestamp": "...", "variable": "...", "action": "extend", "target": "ExO:0000245", "evidence": ["BioPortal: 0.65"], "approved_by": "automatic"}
```

## Output

Report a summary:
- Total classes created
- External classes imported (reuse + extend)
- Domain groups created
- Intermediate classes created
- Validation result

## Available MCP Tools
- `search_classes`, `find_similar` — check for existing classes before creating
- `lookup_bioportal`, `lookup_ols` — cross-reference external ontologies
- `prefetch_xref` — batch cache warming for BioPortal lookups
- `get_hierarchy` — inspect existing hierarchy for placement
- `create_class` — create a new OWL class with annotations
- `import_external_class` — import an external class with equivalence link
- `add_annotation` — add annotations to classes
- `validate_ontology` — consistency check after each batch
- `get_stats` — verify counts and metadata completeness
