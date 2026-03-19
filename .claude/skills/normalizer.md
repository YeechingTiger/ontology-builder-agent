# Normalizer Skill

## Purpose
Standardize Variable Extraction Records to canonical value sets for units, data types, spatial resolution, and temporal resolution.

## Canonical Value Sets

### Units (UCUM where applicable)
- "ug/m3", "micrograms per cubic meter" → "ug.m-3"
- "mm", "millimeters" → "mm"
- "percent", "%" → "%"
- "count", "number" → "{count}"
- "degrees celsius", "°C" → "Cel"
- "hPa" → "hPa"
- "W/m2" → "W.m-2"
- "dBA" → "dB(A)"
- "meters" → "m"
- "dimensionless" → "1"

### Spatial Resolution
Canonical values: point, grid_250m, grid_500m, grid_800m, grid_1km, grid_4km, census_block_group, census_tract, zcta5, county, state, national, global

Common mappings:
- "block group", "BG", "census block group" → census_block_group
- "tract", "census tract" → census_tract
- "~1 km", "0.01 degree" → grid_1km
- "800m" → grid_800m
- "250m" → grid_250m
- "~500m" → grid_500m
- "county" → county
- "global" → global

### Temporal Resolution
Canonical values: sub_daily, daily, biweekly, monthly, annual, multi_year, static

Common mappings:
- "daily", "day" → daily
- "biweekly", "16-day" → biweekly
- "monthly", "month" → monthly
- "annual", "yearly", "year" → annual
- "static", "one-time" → static

### Data Types
Canonical values: integer, float, string, boolean, categorical

Common mappings:
- "Double", "Real", "Float32" → float
- "Integer", "Int", "OID" → integer
- "String", "Text", "Char" → string

## Instructions

### IRI Name Canonicalization
When creating class labels that will become OWL class IRIs:
- Convert to CamelCase for class names (e.g., "lapophalf" → "LowAccessPopulationHalfMile")
- Keep the original variable name in spaceo:originalName annotation
- Use consistent naming: capitalize first letter, no underscores in class names

1. For each VariableExtractionRecord:
   - Normalize unit to UCUM. If no standard mapping, keep original with a note.
   - Normalize spatial_resolution to canonical enum. If unclear, use Claude's judgment.
   - Normalize temporal_resolution to canonical enum.
   - Normalize data_type to canonical enum.
   - If description is terse (< 10 words), enrich using domain knowledge about the source dataset.

2. Output: same VariableExtractionRecord schema with standardized values.

## Output Format
JSON list of normalized VariableExtractionRecords.
