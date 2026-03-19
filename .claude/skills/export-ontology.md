# Export Ontology

## Purpose
Export the ontology in a requested format after running validation. Supports Turtle, RDF/XML, JSON-LD, markdown catalog, and JSON catalog.

## When to Use
- User asks to export, save, or download the ontology
- User asks for a "catalog" or human-readable summary
- User wants to share the ontology as a file

## Input
The user provides:
- **format** (optional): Desired output format. If not specified, ask. Options:
  - `turtle` — Turtle (.ttl) — recommended for readability
  - `rdf-xml` — RDF/XML (.owl or .rdf)
  - `json-ld` — JSON-LD (.jsonld)
  - `markdown` — Human-readable markdown catalog
  - `json` — JSON concept catalog

- **output path** (optional): Where to write the file. If not specified, use a default path and report it.

If no format is specified, ask: "Which format would you like? Options: Turtle (default), RDF/XML, JSON-LD, Markdown catalog, JSON catalog."

## Process

### Step 1: Validate before export
Call `validate_ontology` to run consistency checks before exporting.

If validation returns errors: report them and ask the user whether to fix them first or export anyway.
If validation returns only warnings: report them, but proceed with export.

### Step 2: Check ontology metadata
Before exporting, verify the ontology declaration includes required metadata.
Call `get_stats` to check for:
- `dcterms:title` — ontology title
- `dcterms:description` — description
- `owl:versionInfo` — version string
- `dcterms:created` — creation date (xsd:dateTime)

If any are missing, prompt the user: "The ontology is missing [field]. Would you like to add it before exporting? (Recommended)"

### Step 3: Export
For OWL serialization formats (Turtle, RDF/XML, JSON-LD): call `export_owl` with the requested format.
For catalog formats (Markdown, JSON): call `export_catalog` with the requested format.

If both an OWL file and a catalog are desired, run both calls.

### Step 4: Verify output
Confirm the export succeeded by checking the returned file path and size.

Report to the user:
- File path(s) written
- Format(s) exported
- Class count in the export
- Any validation warnings that were bypassed

## Namespace Hygiene Check (before Turtle export)
For Turtle exports specifically, verify:
- `@prefix skos: <http://www.w3.org/2004/02/skos/core#>` is declared
- `@prefix dcterms: <http://purl.org/dc/terms/>` is declared
- `@prefix owl: <http://www.w3.org/2002/07/owl#>` is declared
- No annotation property is used as the target of `owl:equivalentClass`
- All `dcterms:created` values use `xsd:dateTime` datatype, not `xsd:string`

Flag any violations before proceeding.

## Available MCP Tools
- `validate_ontology` — run pre-export consistency checks
- `get_stats` — check ontology metadata completeness
- `export_owl` — export in OWL serialization format (turtle, rdf-xml, json-ld)
- `export_catalog` — export as human-readable catalog (markdown, json)
