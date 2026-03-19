# Ingest Dictionary

## Purpose
Parse any data dictionary into a structured list of variable extraction records. Auto-detects format and applies the appropriate parsing strategy. Outputs a JSON array of `VariableExtractionRecord` objects.

## When to Use
- User provides a file path or URL to a data dictionary, codebook, or metadata file
- User says "parse this file" or "extract variables from X"
- First step before `normalize-variables` and `build-hierarchy`

## Input
The user provides:
- **source** (required): File path or URL
- **source_dataset** (optional): A label for the dataset (e.g., "USDA Food Access Atlas 2019"). If not provided, infer from the file name or ask.
- **filter_fields** (optional): Field names to include or exclude (for large dictionaries)

If source is missing, ask for it.

## Format Auto-Detection

Determine format from file extension or URL:

| Pattern | Format | Strategy |
|---|---|---|
| `.csv` | CSV | Tabular parsing |
| `.xlsx`, `.xls` | Excel | Tabular parsing |
| `.pdf` | PDF | LLM extraction |
| `.nc` | NetCDF | Scientific metadata parsing |
| `.xml` (FGDC/ISO metadata) | XML metadata | Structured XML parsing |
| URL ending in `/query?...` or `/FeatureServer/...` | REST API | JSON/HTML web fetch |
| URL (other) | Web page | Web fetch + LLM extraction |

If the format is ambiguous, ask: "Is this a [format A] or [format B] file?"

When multiple sources exist for the same dataset (e.g., a NetCDF file + an XML metadata file), parse both and merge. Scientific metadata files take precedence for attribute-level fields; XML metadata fills in spatial/temporal coverage gaps.

## Process

### Strategy A: Tabular (CSV / Excel)
1. For Excel: identify the worksheet containing variable definitions. Look for sheets named "Variable Lookup", "Data Dictionary", "Codebook", or sheets with columns like "Field", "Variable", "Name", "Description".
2. Identify the header row. Map column names to record fields:
   - "Field", "Variable", "Name", "Variable Name" → `original_name`
   - "LongName", "Label", "Long Name" → `description` (if no dedicated Description column)
   - "Description", "Definition" → `description`
   - "Unit", "Units" → `unit`
   - "Type", "Data Type" → `data_type`
3. For each data row, create a `VariableExtractionRecord` with `confidence: 1.0` (deterministic).
4. Skip rows where both `original_name` and `description` are empty.

Tools: `Bash` (Python with openpyxl or csv module), `Read`

### Strategy B: PDF (text-extractable)
1. Read the PDF using Claude's native PDF reader.
2. Scan for:
   - Tables containing variable names, descriptions, units
   - Sections titled "Variables", "Data Dictionary", "Codebook", "Fields"
   - Structured lists of variable definitions
3. For each variable found, assign confidence based on extraction clarity:
   - Clear labeled table → 0.9–1.0
   - Structured list → 0.7–0.9
   - Extracted from prose → 0.5–0.7
4. If the PDF has no extractable text (scanned image), return status `"failed"` with explanation.
5. Include `raw_context` (surrounding text) for each variable for downstream disambiguation.

Tools: `Read` (Claude reads PDFs natively)

### Strategy C: NetCDF / Scientific Metadata
1. For NetCDF files (`.nc`): run a Python script using `netCDF4` or `xarray` to extract:
   - Variable names (exclude coordinate variables: lat, lon, time, level, crs)
   - CF attributes: `long_name`, `units`, `_FillValue`, `standard_name`
   - Global attributes: `title`, `source`, `references`, `Conventions`
2. For FGDC/ISO XML metadata (`.xml`): parse using Python's `xml.etree.ElementTree`:
   - Entity and attribute information (`eainfo` section)
   - Spatial domain (bounding coordinates, resolution)
   - Temporal coverage (`timeinfo`)
3. Assign `confidence: 1.0` for fields read directly from structured attributes.
4. If descriptions are terse (< 5 words), enrich using domain knowledge about the dataset.
5. When both a NetCDF file and XML metadata exist for the same dataset, run both and merge.

Tools: `Bash` (Python with netCDF4/xarray/xml.etree)

### Strategy D: Web / REST API
1. For REST API endpoints (ArcGIS, CKAN, data portals):
   - Fetch the endpoint URL
   - Parse the JSON/HTML response for field definitions
   - Extract: field name, alias/description, data type
   - Assign confidence 0.8–1.0 for structured API responses
2. For web documentation pages:
   - Fetch the page content
   - Identify variable tables, definition lists, or structured descriptions
   - Extract variable metadata
   - Assign confidence 0.6–0.8 for web page extraction
3. Filter out administrative/system fields:
   - Skip: `OBJECTID`, `Shape`, `Shape_Length`, `Shape_Area`, geometry fields
   - Skip: fields that are purely identifiers unless they have analytical meaning (e.g., FIPS codes used as spatial keys may be worth keeping)

Tools: `WebFetch`, `Bash`

## Output Format

A JSON array of `VariableExtractionRecord` objects:
```json
[
  {
    "original_name": "lapophalf",
    "description": "Low-income population living more than 1/2 mile from a supermarket",
    "unit": null,
    "data_type": "integer",
    "spatial_resolution": "census tract",
    "temporal_resolution": "annual",
    "source_dataset": "USDA Food Access Research Atlas",
    "source_format": "excel",
    "confidence": 1.0,
    "raw_context": null
  }
]
```

Also report:
- Total variables extracted
- Source format detected
- Any rows skipped and why
- Status: `"success"` (>0 variables) or `"failed"` (0 variables)

If status is `"failed"`, describe the reason and suggest alternatives (e.g., "This PDF appears to be scanned — try obtaining the data dictionary in CSV format").

## Available MCP Tools
- `Read` — read files including PDFs
- `Bash` — run Python scripts for Excel, NetCDF, and XML parsing
- `WebFetch` — fetch web pages and API endpoints
