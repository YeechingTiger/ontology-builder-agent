# Integrate — Phase 4: Connect to External Ontologies

## Purpose
Align the local ontology with external standards: add owl:imports, establish equivalence/seeAlso links, merge overlapping concepts, and resolve conflicts. Ensures interoperability.

## When to Use
- User says "align with ENVO", "import BFO", "map to external ontology"
- After modeling (Phase 3), when external alignment is needed
- User wants to merge two versions or resolve duplicate concepts

## Process

### Step 1: Add owl:imports
Call `add_import` for each external ontology to formally import:
- Upper ontologies (BFO, PATO, UO)
- Domain ontologies (ENVO, CHEBI, EFO)

### Step 2: Establish Cross-References
For each local class that has an external equivalent:
- Call `lookup_bioportal` or `lookup_ols` to find matches
- Call `import_external_class` with link_type="equivalent" for exact matches
- Call `add_annotation` with rdfs:seeAlso for related-but-not-equivalent concepts
- Call `get_external_class` for detailed external class information

### Step 3: Batch Cross-Reference
For efficiency with many classes:
- Call `prefetch_xref` with comma-separated labels and target ontologies
- Iterate through results and establish links

### Step 4: Merge Duplicates
If overlapping concepts exist between local and imported:
- Call `propose_merge` to preview the merge
- Call `execute_merge` to combine (user chooses which survives)
- Call `diff_ontologies` to compare versions before/after

### Step 5: Verify Integration
- Call `validate_ontology` to check for broken references
- Call `run_reasoner` to verify consistency after imports
- Call `sparql_query` to verify cross-references exist:
  ```sparql
  SELECT ?local ?external WHERE {
    ?local owl:equivalentClass ?external .
    FILTER(STRSTARTS(STR(?external), "http://purl.obolibrary.org"))
  }
  ```

## Available MCP Tools
- `add_import` — add owl:imports declaration
- `lookup_bioportal` — search BioPortal
- `lookup_ols` — search OLS
- `get_external_class` — fetch external class details
- `import_external_class` — import with equivalence/seeAlso
- `prefetch_xref` — batch pre-fetch cross-references
- `propose_merge` — preview merge of two classes
- `execute_merge` — execute merge
- `diff_ontologies` — compare two OWL files
- `add_annotation` — add rdfs:seeAlso links
- `validate_ontology` — check for issues
- `run_reasoner` — consistency check
- `sparql_query` — verify cross-references via SPARQL
