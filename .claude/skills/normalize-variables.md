# Normalize Variables

## Purpose
Standardize a list of `VariableExtractionRecord` objects to canonical value sets for units, data types, spatial resolution, and temporal resolution. Produces a normalized JSON array ready for `build-hierarchy`.

## When to Use
- After `ingest-dictionary` produces raw extraction records
- Before `build-hierarchy` or `add-concept` batch operations
- When variable metadata uses inconsistent or non-canonical values

## Input
- **records** (required): A JSON array of `VariableExtractionRecord` objects (output from `ingest-dictionary`)
- **enrich_descriptions** (optional, default: true): Whether to enrich terse descriptions using domain knowledge

## Canonical Value Sets

### Units (UCUM where applicable)
| Raw value | Canonical |
|---|---|
| "ug/m3", "micrograms per cubic meter", "µg/m³" | `ug.m-3` |
| "mm", "millimeters", "millimeter" | `mm` |
| "percent", "%", "pct" | `%` |
| "count", "number", "n" | `{count}` |
| "degrees celsius", "°C", "deg C" | `Cel` |
| "hPa", "hectopascal" | `hPa` |
| "W/m2", "watts per square meter" | `W.m-2` |
| "dBA", "dB(A)" | `dB(A)` |
| "meters", "m" | `m` |
| "dimensionless", "unitless", "none" | `1` |
| "km", "kilometers" | `km` |
| "index", "score" | `{index}` |

If no standard UCUM mapping exists, keep the original value and add a note.
If `unit` is null, leave it null.

### Spatial Resolution
Canonical values: `point`, `grid_250m`, `grid_500m`, `grid_800m`, `grid_1km`, `grid_4km`, `census_block_group`, `census_tract`, `zcta5`, `county`, `state`, `national`, `global`

| Raw value | Canonical |
|---|---|
| "block group", "BG", "census block group" | `census_block_group` |
| "tract", "census tract" | `census_tract` |
| "ZCTA", "zip code", "ZIP" | `zcta5` |
| "~1 km", "0.01 degree", "1 km" | `grid_1km` |
| "800m", "~800m" | `grid_800m` |
| "250m", "~250m" | `grid_250m` |
| "~500m", "500m" | `grid_500m` |
| "4 km", "~4km" | `grid_4km` |
| "county" | `county` |
| "state" | `state` |
| "national" | `national` |
| "global" | `global` |

If unclear, use best judgment. If truly ambiguous, keep the original and flag it.

### Temporal Resolution
Canonical values: `sub_daily`, `daily`, `biweekly`, `monthly`, `annual`, `multi_year`, `static`

| Raw value | Canonical |
|---|---|
| "daily", "day", "24-hour" | `daily` |
| "biweekly", "16-day", "bi-weekly" | `biweekly` |
| "monthly", "month" | `monthly` |
| "annual", "yearly", "year", "per year" | `annual` |
| "static", "one-time", "snapshot", "census year" | `static` |
| "multi-year", "5-year", "3-year average" | `multi_year` |
| "hourly", "sub-daily" | `sub_daily` |

### Data Types
Canonical values: `integer`, `float`, `string`, `boolean`, `categorical`

| Raw value | Canonical |
|---|---|
| "Double", "Real", "Float32", "float64", "numeric" | `float` |
| "Integer", "Int", "OID", "int32", "int64", "Long" | `integer` |
| "String", "Text", "Char", "VARCHAR" | `string` |
| "Boolean", "bool", "flag" | `boolean` |
| "Coded", "Category", "Enum" | `categorical` |

## Process

### Step 1: Normalize each record
For each `VariableExtractionRecord`:
1. Normalize `unit` using the UCUM mapping table above
2. Normalize `spatial_resolution` to the canonical enum
3. Normalize `temporal_resolution` to the canonical enum
4. Normalize `data_type` to the canonical enum

### Step 2: Canonicalize the class label
Derive a canonical CamelCase label for the OWL class IRI:
- Strip leading/trailing whitespace
- Remove special characters (keep alphanumeric and spaces)
- Split on spaces, underscores, and camelCase boundaries
- Capitalize each word and join: `"lap_oph_half"` → `"LapOphHalf"`
- For abbreviations that have a known expansion (from description), prefer the expanded form:
  `"lapophalf"` + description "Low-income population, 1/2 mile" → `"LowIncomePopulationHalfMile"`
- Store the original variable name in `original_name` (do not overwrite it)
- Store the canonical label separately as `canonical_label`

### Step 3: Enrich terse descriptions (if enabled)
If a description is fewer than 10 words and additional context is available (from `raw_context` or the dataset name):
- Expand the description to a complete, self-contained sentence
- Mark `enriched: true` on the record

### Step 4: Flag low-confidence records
Records with `confidence < 0.5`: flag as `status: "rejected"`, exclude from output.
Records with `confidence 0.5–0.8`: flag as `status: "flagged"`, include but note they need review.
Records with `confidence >= 0.8`: flag as `status: "accepted"`.

## Output Format

A JSON array of normalized records:
```json
[
  {
    "original_name": "lapophalf",
    "canonical_label": "LowIncomePopulationHalfMile",
    "description": "Count of low-income population living more than 1/2 mile from the nearest supermarket",
    "unit": "{count}",
    "data_type": "integer",
    "spatial_resolution": "census_tract",
    "temporal_resolution": "annual",
    "source_dataset": "USDA Food Access Research Atlas",
    "source_format": "excel",
    "confidence": 1.0,
    "status": "accepted",
    "enriched": false,
    "raw_context": null
  }
]
```

Also report:
- Total records normalized
- Counts by status: accepted / flagged / rejected
- Fields where canonical mapping was not found (kept original)

## Available MCP Tools
No MCP tools are required. This skill operates on the JSON input using Claude's reasoning capabilities.

Optionally, if description enrichment requires domain lookup:
- `WebFetch` — fetch dataset documentation pages for context
