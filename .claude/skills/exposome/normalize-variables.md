# Normalize Variables — Exposome Domain Skill

## Purpose
Standardize extracted variable records: canonicalize names to CamelCase, map units to UCUM, assign spatial/temporal resolution from canonical lists, and determine data types.

## When to Use
- After ingesting a data dictionary (ingest-dictionary skill)
- User says "normalize these variables", "standardize units"
- Before batch import into the ontology

## Process

### Step 1: Canonicalize Names
Convert original_name to CamelCase label:
- `pm25_annual` → `PM25Annual`
- `mean_temperature_celsius` → `MeanTemperatureCelsius`
- `NO2_ppb` → `NO2Ppb`

Rules:
- Remove underscores, hyphens; capitalize word boundaries
- Preserve known abbreviations (PM25, NO2, SO2, CO, O3)
- Remove units from names (they go in annotations)

### Step 2: Map Spatial Resolution
Map free-text spatial descriptions to canonical values from domain.yaml:
- "1 km grid" → `grid_1km`
- "census tract level" → `census_tract`
- "county" → `county`
- "ZIP code" → `zcta5`

Valid values: point, grid_250m, grid_500m, grid_800m, grid_1km, grid_4km, census_block_group, census_tract, zcta5, county, state, national, global

### Step 3: Map Temporal Resolution
Map free-text temporal descriptions to canonical values:
- "yearly" → `annual`
- "monthly average" → `monthly`
- "daily" → `daily`
- "one-time" → `static`

Valid values: sub_daily, daily, biweekly, monthly, annual, multi_year, static

### Step 4: Standardize Units
Convert to UCUM notation where possible:
- "micrograms per cubic meter" → `ug/m3`
- "parts per billion" → `ppb`
- "degrees Celsius" → `Cel`
- "percent" → `%`
- "count" → `1` (dimensionless)

### Step 5: Suggest Parent Class
Based on the variable's description and domain.yaml top_level_categories, suggest a parent:
- Pollutant concentration → AirQuality
- Temperature/precipitation → Climate
- Land use fraction → LandUse
- Demographic indicator → SocialEnvironment

Use `search_classes` and `find_similar` to check if a suitable parent already exists.

### Step 6: Output
Return normalized records ready for `import_batch` or individual `create_class` calls.

## Reference
- Domain config: `.claude/skills/exposome/domain.yaml`
- Canonical resolutions: `models/schemas.py` — `SPATIAL_RESOLUTIONS`, `TEMPORAL_RESOLUTIONS`
