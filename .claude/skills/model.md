# Model — Phase 3: Structure Concepts Formally

## Purpose
Add formal OWL semantics to captured concepts: restrictions (existential, universal, cardinality), disjointness, properties, and design patterns. This transforms a flat taxonomy into a rich ontology.

## When to Use
- User says "add restrictions", "make these disjoint", "apply pattern"
- After capturing concepts (Phase 2), when structure is needed
- User wants to formally model relationships between concepts

## Process

### Step 1: Identify Modeling Needs
Review existing hierarchy:
- Call `get_hierarchy` for overview
- Call `list_properties` on key classes
- Call `validate_ontology` to find structural gaps

Determine what formal semantics are needed:
- **Restrictions:** "every X has some Y" → existential; "only Y" → universal
- **Cardinality:** "exactly 1 unit" → exact; "at least 1 source" → min
- **Disjointness:** sibling classes that cannot overlap
- **Patterns:** recurring structures (measurement, value partition, spatial-temporal)

### Step 2: Create Properties (if needed)
Call `create_property` for each needed property:
- **Object properties:** link classes to classes (e.g., hasAgent, measuresQuality)
- **Data properties:** link classes to literals (e.g., hasValue, hasName)

### Step 3: Add Restrictions
Call `add_restriction` for each axiom:
- `restriction_type="some"` — existential (hasAgent some Chemical)
- `restriction_type="all"` — universal (hasAgent only Chemical)
- `restriction_type="exact"` — exact cardinality (hasUnit exactly 1)
- `restriction_type="min"` — minimum cardinality
- `restriction_type="max"` — maximum cardinality

### Step 4: Add Disjointness
Call `add_disjoint` with JSON array of sibling class IRIs.
Apply to every set of siblings that should not overlap.

### Step 5: Apply Design Patterns
For recurring structures, use `apply_pattern`:
- **measurement:** variable with quality + unit
- **value-partition:** closed set of categorical values
- **spatial-temporal:** variable with resolution metadata
- **provenance:** variable with dataset lineage

Or call `create_value_partition` directly for enumerated types.

Use `list_patterns` to see available patterns.

### Step 6: Verify
- Call `get_class` on modified classes to verify restrictions
- Call `validate_ontology` for structural issues
- Call `run_reasoner` to check logical consistency

## Available MCP Tools
- `create_property` — create data/object properties
- `add_restriction` — add OWL restriction axioms
- `add_disjoint` — declare mutual disjointness
- `apply_pattern` — instantiate design pattern
- `create_value_partition` — create enumerated type
- `list_properties` — list properties on a class
- `get_hierarchy` — inspect class tree
- `get_class` — check class details
- `validate_ontology` — structural validation
- `run_reasoner` — DL consistency check
