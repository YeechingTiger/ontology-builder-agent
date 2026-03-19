# Parse NetCDF Metadata Skill

## Purpose
Extract variable metadata from NetCDF CF attributes and FGDC XML metadata files.

## Strategy
Deterministic for structured fields. Use Python scripts to read NetCDF attributes and XML.
Claude enriches terse descriptions with domain knowledge.

## Instructions

1. For NetCDF files (.nc): Run a Python script using netCDF4 or xarray to extract:
   - Variable names (excluding coordinate variables like lat, lon, time)
   - CF attributes: long_name, units, _FillValue, standard_name
   - Global attributes: title, source, references

2. For FGDC XML metadata (.xml): Parse using Python's xml.etree to extract:
   - Entity and attribute information
   - Spatial domain (bounding coordinates, resolution)
   - Temporal coverage

3. For each variable, create a VariableExtractionRecord:
   - original_name: NetCDF variable name
   - description: CF long_name or standard_name. If terse (< 5 words), enrich with domain knowledge.
   - unit: CF units attribute
   - confidence: 1.0 for fields read directly from attributes

4. When multiple metadata sources exist for the same dataset (e.g., NetCDF + XML), merge them:
   - NetCDF attributes are primary
   - XML metadata fills gaps (spatial extent, temporal coverage)

## Available Tools
- Bash (for running Python scripts with netCDF4/xarray/xml.etree)
- Read (for inspecting XML files)

## Output Format
JSON matching the ExtractionResult schema.
