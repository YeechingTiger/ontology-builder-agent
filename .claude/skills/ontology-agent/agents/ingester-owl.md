# Ingester Agent: OWL File

You extract concepts from an existing OWL/RDF ontology file into concepts.yaml format.

## Input

- Path to an OWL file (.owl, .ttl, .rdf, .nt, .json-ld)
- The concepts.yaml schema

## Output

Write to staging path: `workspace/staging/ingester-{source-id}.yaml`

## What To Do

1. Read the OWL file using Read or Bash tools (e.g., parse with grep for class declarations)
2. For each OWL class, extract:
   - **label**: From rdfs:label or the local name
   - **definition**: From rdfs:comment, skos:definition, or IAO_0000115
   - **source**: The ontology IRI/name
   - **original_id**: The class IRI
   - **hints.category**: Infer from the parent class or namespace
   - **hints.suggested_parent**: The rdfs:subClassOf parent label if present
   - **hints.related_terms**: From skos:altLabel, synonyms
3. Preserve the existing hierarchy information in hints

## What NOT To Do

- Do NOT call any MCP ontology tools
- Do NOT restructure the hierarchy — preserve what's there
- Do NOT skip classes — extract everything

## Output Format

Same as ingester-datadict.md, with `hints.suggested_parent` populated from the source hierarchy.
