# Add Concept

## Purpose
Add a single concept (OWL class) to the ontology with full metadata and cross-referencing.

## When to Use
- User provides a concept name, definition, and optional metadata
- User wants to add a variable/term to the ontology
- User says "add X to the ontology" or "create a class for X"

## Input
The user provides some or all of:
- **name** (required): The concept name
- **definition** (required): Human-readable definition
- **parent**: Parent class (name or IRI). If not provided, ask or infer from hierarchy.
- **source**: Source dataset or reference
- **metadata**: Any of: unit, spatial_resolution, temporal_resolution, data_type, original_name, confidence

If `name` or `definition` is missing, ask the user before proceeding.

## Process

### Step 1: Check for duplicates
Call `search_classes` with an exact label match to see if this concept already exists.
Call `find_similar` with the label and definition to check for near-duplicates.

If an exact match is found: present the match and ask — merge, skip, or create anyway?
If a near-duplicate is found: show it with its IRI and ask the user to confirm intent.

### Step 2: Cross-reference external ontologies
Call `lookup_bioportal` with the concept name, targeting ontologies relevant to the domain.
Call `lookup_ols` if BioPortal returns no strong matches.

Evaluate each result:
- **Exact label + similar definition**: strong match — offer to reuse (owl:equivalentClass)
- **Related concept found**: offer to extend (create as subclass of the external class)
- **No relevant match**: offer to create a new independent class

Present the user with alignment options:
```
External matches for "[concept name]":
  1. [ExternalOntology:IRI] "[label]" — [definition snippet]
     Suggested action: REUSE (owl:equivalentClass)
  2. [ExternalOntology:IRI] "[label]" — [definition snippet]
     Suggested action: EXTEND (create subclass)

Options:
  A) Reuse option 1 (import with equivalentClass)
  B) Extend option 1 (create subclass)
  C) Create new class with rdfs:seeAlso to option 1
  D) Create new class with no cross-reference
```

Wait for user selection before proceeding. If no external matches, proceed directly to Step 3.

### Step 3: Determine placement in hierarchy
If parent is already specified: verify it exists via `search_classes` or `get_hierarchy`.
If parent is not specified:
  - Call `get_hierarchy` to inspect the current tree
  - Suggest the best-fit parent based on the concept's definition and existing structure
  - Show the suggestion and ask the user to confirm or choose a different parent

If no suitable parent exists: offer to create an intermediate class first, then place this concept under it.

### Step 4: Create the class
Call `create_class` with all collected information:
- **label**: CamelCase version (e.g., "air quality index" → "AirQualityIndex")
- **definition**: the user-provided definition
- **parent_iri**: confirmed parent IRI
- **source**: source dataset or reference
- **annotations** (set only those that apply):
  - `spaceo:originalName` — original variable name before canonicalization
  - `spaceo:confidence` — extraction confidence (xsd:decimal, 0.0–1.0)
  - `spaceo:approvalMethod` — one of: automatic, human_approved, human_modified
  - `spaceo:spatialResolution` — canonical spatial resolution string
  - `spaceo:temporalResolution` — canonical temporal resolution string
  - `spaceo:unit` — unit of measurement (UCUM preferred)
  - `dcterms:created` — current timestamp (xsd:dateTime, auto-filled)
  - `dcterms:source` — source reference

If the user chose REUSE in Step 2: call `import_external_class` instead of `create_class`, then add `owl:equivalentClass` to the external IRI.
If the user chose EXTEND: call `import_external_class` for the parent, then `create_class` as a subclass.
If the user chose CREATE WITH seeAlso: call `create_class`, then `add_annotation` with `rdfs:seeAlso` pointing to the external IRI.

### Step 5: Verify
Call `get_class` with the new class IRI to confirm it was created correctly.

Report to the user:
- IRI assigned
- Parent class
- Annotations set
- Any cross-references (equivalentClass, seeAlso)
- Any warnings from the server

## Annotation Requirements

Every class MUST have:
- `rdfs:label` — display name (human-readable)
- `skos:definition` — human-readable definition
- `dcterms:created` — creation timestamp (xsd:dateTime)

Every class SHOULD have (when applicable):
- `dcterms:source` — source dataset or publication
- `spaceo:originalName` — original variable name before canonicalization
- `spaceo:confidence` — extraction confidence (xsd:decimal, 0.0–1.0)
- `spaceo:approvalMethod` — one of: automatic, human_approved, human_modified
- `spaceo:spatialResolution` — canonical spatial resolution
- `spaceo:temporalResolution` — canonical temporal resolution
- `spaceo:unit` — unit of measurement

## Namespace Rules
Use standard vocabulary IRIs only — never create local surrogates:
- `skos:definition`, `skos:altLabel` from `http://www.w3.org/2004/02/skos/core#`
- `dcterms:source`, `dcterms:created` from `http://purl.org/dc/terms/`
- Custom properties under `spaceo:` → `http://spacescans.org/ontology/spaceo#`

## Available MCP Tools
- `search_classes` — find existing classes by label (exact match)
- `find_similar` — fuzzy search by label and definition
- `lookup_bioportal` — cross-reference in BioPortal ontologies
- `lookup_ols` — cross-reference in OLS (Ontology Lookup Service)
- `get_hierarchy` — inspect current class tree for placement decisions
- `create_class` — create a new OWL class with annotations
- `import_external_class` — import an external class with equivalence link
- `add_annotation` — add or update annotations on an existing class
- `get_class` — retrieve class details to verify creation
