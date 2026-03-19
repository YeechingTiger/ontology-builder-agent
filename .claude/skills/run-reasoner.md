# Run Reasoner

## Purpose
Invoke a Description Logic reasoner (HermiT, bundled with owlready2) to check ontology consistency, infer class hierarchy, and detect logical errors.

## When to Use
- After adding a batch of classes or relationships
- Before exporting the ontology
- When the user asks "is the ontology consistent?"
- After adding equivalentClass or disjointness axioms

## What the Reasoner Checks
1. **Consistency**: Are there unsatisfiable classes (classes that cannot have instances)?
2. **Inferred hierarchy**: Does the reasoner infer additional SubClassOf relationships from the axioms?
3. **Classification**: Are there classes that should be reclassified based on their restrictions?
4. **Disjointness violations**: Do any classes violate disjointness axioms?

## Process

### Step 1: Save current state
Before reasoning, save a checkpoint of the current ontology state in case the reasoner modifies the hierarchy.

### Step 2: Run the reasoner
Use owlready2's built-in reasoner interface:
```python
# In a Bash tool call:
cd ontology-builder-mcp && .venv/bin/python -c "
import owlready2
# Load the ontology
onto = owlready2.get_ontology('file://data/ontology.ttl').load()
try:
    with onto:
        owlready2.sync_reasoner(infer_property_values=True)
    print('CONSISTENT: Ontology passed reasoner check')
    # Report inferred axioms
    for cls in onto.classes():
        inferred = [p for p in cls.is_a if hasattr(p, 'iri')]
        if len(inferred) > 1:
            print(f'  {cls.name} has {len(inferred)} parents (may include inferred)')
except owlready2.OwlReadyInconsistentOntologyError:
    print('INCONSISTENT: Ontology has logical errors')
    # Try to identify the unsatisfiable classes
    for cls in onto.classes():
        if owlready2.Nothing in cls.equivalent_to:
            print(f'  Unsatisfiable: {cls.name}')
"
```

### Step 3: Report results
Present to user:
- Consistent or inconsistent
- Any unsatisfiable classes (with explanation of why)
- Any inferred SubClassOf relationships
- Any reclassifications
- Recommendations for fixing inconsistencies

### Step 4: If inconsistent
Suggest fixes:
- Check for accidental equivalentClass axioms (especially to annotation properties)
- Check for disjointness violations
- Check for domain/range conflicts on properties
- Review recently added axioms

## When NOT to Run
- On very large ontologies (>10,000 classes) without warning the user — HermiT can be slow
- If the ontology is purely a taxonomy with no OWL restrictions — the reasoner won't find anything useful

## Available MCP Tools
- `validate_ontology` — structural checks (run this first, it's faster)
- `export_owl` — may need to export before running external reasoner
- `get_stats` — check ontology size before reasoning

## Note
The MCP server's `validate_ontology` tool performs structural checks (orphans, missing labels, missing definitions). The reasoner performs logical checks (consistency, satisfiability). Both are valuable and complementary — run `validate-ontology` skill first, then this skill.
