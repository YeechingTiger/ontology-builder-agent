# Release — Phase 6: Export and Ship

## Purpose
Export the ontology in standard formats, generate documentation catalogs, create version snapshots, and prepare for distribution. This is the final phase before publication.

## When to Use
- User says "export", "release", "ship", "generate Turtle file"
- After evaluation (Phase 5), when the ontology is ready
- User wants documentation or catalog output

## Process

### Step 1: Final Validation
Run a quick pre-release check:
- Call `validate_ontology` — must have zero errors (warnings acceptable)
- Call `run_reasoner` — must be consistent
- Call `get_stats` — record metrics for release notes

### Step 2: Export OWL Files
Call `export_owl` with desired format(s):
- **Turtle** (default, recommended): `format="turtle"`
- **RDF/XML**: `format="rdfxml"`
- **N-Triples**: `format="ntriples"`
- **JSON-LD**: `format="jsonld"`

Specify output_path or use defaults. The export engine remaps local annotation IRIs to standard vocabulary IRIs (skos:definition, dcterms:source, etc.).

### Step 3: Generate Human-Readable Catalog
Call `export_catalog` with desired format:
- **Markdown**: `format="markdown"` — best for documentation
- **JSON**: `format="json"` — best for programmatic use
- **YAML**: `format="yaml"` — best for config/review

### Step 4: Verify Export
Use `sparql_query` on the exported file (or the in-memory ontology) to spot-check:
```sparql
SELECT (COUNT(?cls) AS ?count) WHERE { ?cls a owl:Class }
```

### Step 5: Prepare Release Notes
Compile:
1. Version number
2. Class count, property count, max depth
3. External ontologies imported
4. Major changes since last version (use `diff_ontologies` if previous version exists)
5. Known limitations

### Output
Provide the user with:
- Path to exported OWL file(s)
- Path to catalog file
- Summary statistics
- Release notes draft

## Available MCP Tools
- `export_owl` — serialize to Turtle/RDF-XML/N-Triples/JSON-LD
- `export_catalog` — generate Markdown/JSON/YAML catalog
- `validate_ontology` — pre-release check
- `run_reasoner` — consistency check
- `get_stats` — metrics for release notes
- `diff_ontologies` — compare with previous version
- `sparql_query` — spot-check exported content
