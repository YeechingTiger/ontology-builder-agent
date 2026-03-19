# Evaluate — Phase 5: Validate and Test the Ontology

## Purpose
Verify the ontology is correct (logically consistent, structurally sound) and useful (answers competency questions, meets coverage goals). Run the reasoner, execute SPARQL competency question tests, and review quality metrics.

## When to Use
- User says "validate", "check consistency", "test the ontology", "run reasoner"
- After modeling/integration, before release
- User wants quality metrics or competency question verification

## Process

### Step 1: Structural Validation
Call `validate_ontology` to detect:
- Missing rdfs:label
- Missing skos:definition
- Orphan classes (no parents, no children)
- Annotation completeness

### Step 2: Run DL Reasoner
Call `run_reasoner` to check:
- **Consistency:** is the ontology logically consistent?
- **Unsatisfiable classes:** which classes have contradictory axioms?
- **Inferred subsumptions:** what new parent-child relationships did the reasoner discover?

If inconsistent: identify the problematic axioms and suggest fixes.

### Step 3: Test Competency Questions via SPARQL
For each competency question from Phase 1, write a SPARQL query and run it:

Call `sparql_query` with the SPARQL string. Example:
```sparql
# CQ: What variables measure air quality?
SELECT ?var ?label WHERE {
  ?var rdfs:subClassOf* spaceo:AirQuality .
  ?var rdfs:label ?label .
}
```

Report which CQs pass (non-empty results) and which fail.

### Step 4: Review Quality Metrics
Call `get_stats` for:
- Class count
- Maximum depth
- Property count
- Source coverage

Assess whether metrics meet project goals.

### Step 5: Spot-Check Key Classes
For 3-5 important classes, call `get_class` and verify:
- Definition is clear and accurate
- Parent is correct
- Restrictions make sense
- Cross-references are present

### Step 6: Generate Evaluation Report
Summarize findings:
1. Reasoner result (consistent/inconsistent)
2. Structural validation warnings count
3. CQ pass/fail table
4. Quality metrics
5. Recommended fixes (if any)

## Available MCP Tools
- `validate_ontology` — structural checks
- `run_reasoner` — DL consistency + inferred subsumptions
- `sparql_query` — SPARQL CQ testing
- `get_stats` — quality metrics
- `get_class` — spot-check individual classes
- `get_hierarchy` — review tree structure
- `get_children` — check specific subtrees
- `get_ancestors` — verify lineage
- `list_properties` — review property assignments
