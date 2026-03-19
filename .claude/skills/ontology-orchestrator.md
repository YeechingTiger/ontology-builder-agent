# Ontology Orchestrator Skill

## Purpose
Top-level entry point for building or extending an exposome ontology from data dictionaries. Manages the full pipeline: Parse → Normalize → Align → Generate.

## Workflows

### Workflow A: Build from Scratch
User provides a list of data dictionary files/URLs. No existing ontology.

1. Ask user for:
   - List of data dictionary files/URLs
   - Autonomy mode: automatic | semi-interactive | manual
2. For each data dictionary:
   a. Select the appropriate parser skill based on file format
   b. Run the parser to produce ExtractionResult
   c. Check: if status is "failed" or 0 variables → halt with error
   d. Filter variables by confidence threshold (reject < 0.5, flag 0.5-0.8)
   e. Run the Normalizer skill on accepted variables
   f. Call prefetch_xref with all variable labels to warm the BioPortal cache
   g. Run the Alignment skill on normalized variables
   h. Run the Generator skill to create OWL classes
3. After all sources processed:
   - Call validate_ontology for final consistency check
   - Call validate_ontology and additionally verify:
     - Exported Turtle uses standard namespace prefixes (skos:, dcterms:)
     - Ontology declaration has metadata (title, version, description)
     - No spurious owl:equivalentClass axioms to annotation properties
     - All dates use xsd:dateTime datatype
   - Call export_owl (turtle format)
   - Call export_catalog (markdown format)
   - Report summary: classes created, sources processed, external classes imported

### Workflow B: Extend Existing Ontology
User provides a new data dictionary and path to existing ontology.

1. Load existing ontology (the MCP server loads from its SQLite3 backend on start)
2. Ask user for the new data dictionary file/URL and autonomy mode
3. Run same pipeline as Workflow A steps 2a-2h
4. After processing:
   - Call diff_ontologies to show what changed
   - Call validate_ontology
   - Export updated ontology and catalog

## Parser Selection

| File Extension / Type | Parser Skill |
|---|---|
| .csv | parse-tabular |
| .xlsx, .xls | parse-tabular |
| .pdf | parse-pdf |
| .nc (NetCDF) | parse-netcdf-meta |
| .xml (FGDC metadata) | parse-netcdf-meta |
| URL (REST endpoint) | parse-web |
| URL (web page) | parse-web |

When a source has multiple formats (e.g., PRISM has PDF + XML), run both parsers and merge results (NetCDF/XML metadata enriches PDF-extracted variables).

## Autonomy Mode Behavior

At each decision point, the orchestrator checks the mode:
- **automatic**: proceed without pausing, log all decisions to provenance.jsonl
- **semi-interactive**: pause at grouping/hierarchy decisions and ambiguous alignments
- **manual**: pause after every variable

## Provenance Tracking

For automatic mode, write a JSONL file (provenance.jsonl) with one entry per decision:
```json
{"timestamp": "2026-03-18T10:30:00Z", "variable": "lapophalf", "action": "extend", "target": "ExO:0000245", "evidence": ["BioPortal match: 0.65"], "approved_by": "automatic"}
```

## Error Recovery

- If BioPortal/OLS is unavailable: log warning, proceed with local-only alignment
- If a parser fails: halt for that source, ask user whether to skip or retry
- If validation fails after a batch: the MCP server handles rollback, re-run alignment with error context

## Available MCP Tools
All tools from the ontology-builder MCP server: create_class, get_class, search_classes, find_similar, lookup_bioportal, lookup_ols, import_external_class, prefetch_xref, validate_ontology, export_owl, export_catalog, get_hierarchy, get_stats, diff_ontologies, etc.
