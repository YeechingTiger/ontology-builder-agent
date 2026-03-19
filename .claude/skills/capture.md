# Capture — Phase 2: Add Concepts to the Ontology

## Purpose
Add individual concepts (OWL classes) to the ontology with full metadata, cross-referencing, and proper hierarchy placement. This covers the work of extracting terms from sources and creating well-annotated classes.

## When to Use
- User provides a concept, variable, or term to add
- User says "add X to the ontology", "create a class for X"
- Batch importing from a data dictionary or source list

## Process

### Step 1: Check for Duplicates
- Call `search_classes` with exact label match
- Call `find_similar` with label + definition (threshold 0.5)

If exact match found: present it, ask — merge, skip, or create anyway?
If near-duplicate found: show with IRI, ask user to confirm intent.

### Step 2: Cross-Reference External Ontologies
- Call `lookup_bioportal` with concept name
- Call `lookup_ols` if BioPortal returns no strong matches

Present alignment options:
- **REUSE** (owl:equivalentClass) — exact match in external ontology
- **EXTEND** — create as subclass of external concept
- **SEE ALSO** (rdfs:seeAlso) — related but not equivalent
- **INDEPENDENT** — no cross-reference

### Step 3: Determine Hierarchy Placement
If parent not specified:
- Call `get_hierarchy` to inspect current tree
- Suggest best-fit parent based on definition
- Ask user to confirm

If no suitable parent exists: offer to create intermediate class first.

### Step 4: Create the Class
Call `create_class` with:
- **label:** CamelCase form
- **definition:** clear, human-readable
- **parent_iri:** confirmed parent
- **source:** source dataset/reference
- **annotations:** spaceo:originalName, spaceo:confidence, spaceo:approvalMethod, etc.

If user chose REUSE: call `import_external_class` with link_type="equivalent"
If user chose SEE ALSO: call `create_class` then `add_annotation` with rdfs:seeAlso

### Step 5: Verify
Call `get_class` to confirm creation. Report: IRI, parent, annotations, cross-references.

### Batch Mode
For multiple concepts, loop Steps 1-5. Use `import_batch` for high-throughput ingestion. Always check for duplicates first.

## Annotation Requirements
Every class MUST have: rdfs:label, skos:definition, dcterms:created
Every class SHOULD have: dcterms:source, spaceo:originalName, spaceo:confidence, spaceo:approvalMethod

## Available MCP Tools
- `create_class` — create a new OWL class
- `get_class` — retrieve class details
- `search_classes` — find existing classes
- `find_similar` — fuzzy duplicate detection
- `lookup_bioportal` — BioPortal cross-reference
- `lookup_ols` — OLS cross-reference
- `import_external_class` — import with equivalence
- `add_annotation` — add/update annotations
- `get_hierarchy` — inspect class tree
- `import_batch` — bulk import variables
