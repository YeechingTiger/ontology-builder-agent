# Ingest Dictionary — Exposome Domain Skill

## Purpose
Parse a data dictionary (CSV, Excel, PDF, or web page) and extract variable definitions into structured records suitable for ontology import.

## When to Use
- User provides a data dictionary file or URL
- User says "ingest this dictionary", "parse these variables", "import from [dataset]"

## Process

### Step 1: Identify Source Format
Determine the format: CSV, Excel (xlsx), PDF, web page, NetCDF metadata, API documentation.

### Step 2: Extract Variables
For each variable/field in the dictionary, extract:
- **original_name**: exact name as it appears in the source
- **description**: definition or description text
- **unit**: unit of measurement (if specified)
- **data_type**: integer, float, string, boolean, categorical
- **spatial_resolution**: spatial granularity (if specified)
- **temporal_resolution**: temporal granularity (if specified)
- **temporal_coverage**: time range (if specified)
- **coding_system**: any coding scheme referenced

### Step 3: Structure as VariableExtractionRecords
Create a JSON array of extraction records following the schema:
```json
{
  "original_name": "pm25_annual",
  "description": "Annual average PM2.5 concentration",
  "unit": "ug/m3",
  "data_type": "float",
  "source_dataset": "ACAG_V5",
  "source_format": "netcdf",
  "spatial_resolution": "grid_1km",
  "temporal_resolution": "annual",
  "temporal_coverage": "1998-2022",
  "coding_system": null,
  "raw_context": "Original column header and any notes",
  "confidence": 0.95
}
```

### Step 4: Assign Confidence Scores
- **0.9-1.0**: clear name + clear definition + unit specified
- **0.7-0.89**: clear name + partial definition
- **0.5-0.69**: ambiguous name or missing definition
- **< 0.5**: unclear, needs human review

### Step 5: Output
Present the extracted records to the user for review. Flag any low-confidence extractions.

The output feeds into the **normalize-variables** skill (next step) or directly into `import_batch`.

## Reference
- Domain config: `.claude/skills/exposome/domain.yaml`
- Schema: `models/schemas.py` — `VariableExtractionRecord`
