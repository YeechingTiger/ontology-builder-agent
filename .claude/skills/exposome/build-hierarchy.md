# Build Hierarchy — Exposome Domain Skill

## Purpose
Batch-create an OWL class hierarchy from a set of normalized variable records. Groups variables under top-level categories, creates intermediate classes as needed, and applies restrictions and disjointness.

## When to Use
- After normalizing variables (normalize-variables skill)
- User says "build the hierarchy", "create classes for these variables"
- Processing a large batch of variables (10+)

## Process

### Step 1: Review Current State
- Call `get_hierarchy` to see what already exists
- Call `get_stats` for current counts
- Identify which top-level categories from domain.yaml exist

### Step 2: Create Missing Top-Level Categories
For each category in domain.yaml.top_level_categories, check if it exists:
- Call `search_classes` with exact match
- If missing, call `create_class` with the category label and definition

### Step 3: Group Variables by Category
Sort normalized variables into their suggested parent categories. For each group:
- If > 5 variables, consider creating an intermediate class (e.g., AirQuality → ParticulateMatter → PM25, PM10)
- If 1-5 variables, attach directly to the top-level category

### Step 4: Batch Create Classes
For each variable, call `create_class` with:
- label (CamelCase)
- definition
- parent_iri (determined in Step 3)
- source (source_dataset)
- original_name
- annotations: confidence, spatialResolution, temporalResolution

Alternatively, use `import_batch` for bulk creation.

### Step 5: Add Restrictions
For variables with known properties:
- Call `add_restriction` with "some" for measuresQuality, hasUnit, derivedFrom
- Apply the `measurement` pattern via `apply_pattern` for variables with quality + unit

### Step 6: Add Disjointness
For each set of sibling classes under the same parent:
- Call `add_disjoint` with their IRIs
- This ensures air quality, water quality, land use, etc. are mutually exclusive

### Step 7: Verify
- Call `get_hierarchy` to review the complete tree
- Call `validate_ontology` to check for issues
- Call `get_stats` to report final counts

## Available MCP Tools
- `create_class` — create individual classes
- `import_batch` — bulk create variables
- `create_property` — create needed properties
- `add_restriction` — add OWL restrictions
- `add_disjoint` — declare disjointness
- `apply_pattern` — apply design patterns
- `get_hierarchy` — review tree
- `get_stats` — count metrics
- `validate_ontology` — check quality
- `search_classes` — find existing classes

## Reference
- Domain config: `.claude/skills/exposome/domain.yaml`
