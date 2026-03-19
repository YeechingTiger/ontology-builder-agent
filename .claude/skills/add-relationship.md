# Add Relationship

## Purpose
Create object properties and OWL restrictions that express relationships between classes. This goes beyond simple SubClassOf hierarchies to enable reasoning and SPARQL queries.

## When to Use
- User wants to define a relationship between two classes (e.g., "PM2.5 is measured in micrograms per cubic meter")
- User wants to add an object property (e.g., "hasSpatialResolution", "measuredIn", "derivedFrom")
- User asks "how are X and Y related?" and wants to formalize the relationship

## Common Relationship Patterns

### Measurement Pattern
Variables are measurements of qualities. Express as:
```
PM25 SubClassOf measuredIn some MicrogramPerCubicMeter
Temperature SubClassOf measuredIn some DegreeCelsius
```
Requires: `measuredIn` object property + unit classes

### Spatial/Temporal Resolution Pattern
```
PM25 SubClassOf hasSpatialResolution value "grid_1km"^^xsd:string
Precipitation SubClassOf hasTemporalResolution value "daily"^^xsd:string
```
Can use data properties (simpler) or object properties with unit individuals (more expressive).

### Provenance Pattern
```
PM25 SubClassOf derivedFrom some ACAG_V5_Dataset
Tmax SubClassOf derivedFrom some PRISM_Dataset
```
Links variables to their source datasets as OWL individuals.

### Cross-Study Equivalence
```
PRISM_Tmax skos:exactMatch EPA_AQS_MaxTemperature
```
Uses SKOS mapping properties for cross-study harmonization.

## Process

### Step 1: Identify the relationship
Ask or infer:
- What are the domain and range classes?
- Is this an object property (class-to-class) or data property (class-to-literal)?
- What is the property name? (use camelCase: `hasSpatialResolution`, `measuredIn`)
- What is the cardinality? (some, only, exactly N, min N, max N)

### Step 2: Check if property exists
Call `list_properties` to see if the property already exists.
If it does, verify domain/range compatibility.
If not, create it with `create_property`.

### Step 3: Create the restriction
Use `create_class` or `update_class` to add OWL restrictions.
For v1, express restrictions as annotations with a note that they should be proper OWL axioms in v2.

### Step 4: Verify with reasoning
After adding relationships, suggest running `validate-ontology` to check for inconsistencies.

## Standard Object Properties to Consider
| Property | Domain | Range | Description |
|----------|--------|-------|-------------|
| `measuredIn` | Variable | Unit | Unit of measurement |
| `hasSpatialResolution` | Variable | SpatialResolution | Spatial grain |
| `hasTemporalResolution` | Variable | TemporalResolution | Temporal grain |
| `derivedFrom` | Variable | Dataset | Source dataset |
| `hasPart` | CompositeVariable | Variable | Part-whole |
| `overlaps` | Variable | Variable | Conceptual overlap |

## Available MCP Tools
- `create_property` — create object/data properties
- `list_properties` — check existing properties
- `add_annotation` — add restriction annotations
- `search_classes` — find domain/range classes
- `validate_ontology` — check consistency after changes
