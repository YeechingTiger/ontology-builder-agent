# Parse Tabular Skill

## Purpose
Parse CSV and Excel data dictionaries with clear column structure into Variable Extraction Records.

## Strategy
Deterministic parsing. Read the file using openpyxl (Excel) or csv (CSV).
Map column headers to Variable Extraction Record fields.

## Instructions

1. Read the file. For Excel, identify the worksheet containing variable definitions (look for sheets named "Variable Lookup", "Data Dictionary", "Codebook", or sheets with columns like "Field", "Variable", "Name").

2. Identify the header row. Map column names to record fields:
   - "Field", "Variable", "Name", "Variable Name" → original_name
   - "LongName", "Label", "Long Name" → description (if no Description column)
   - "Description", "Definition" → description
   - "Unit", "Units" → unit
   - "Type", "Data Type" → data_type

3. For each data row, create a VariableExtractionRecord:
   - confidence: 1.0 (deterministic)
   - source_format: "excel" or "csv"
   - source_dataset: provided by orchestrator
   - If a required field (original_name, description) is missing: confidence = 0.0, skip the row

4. Return an ExtractionResult with status "success" if >0 variables extracted, "failed" if 0.

## Available Tools
- Bash (for running Python scripts with openpyxl)
- Read (for inspecting file contents)

## Output Format
JSON matching the ExtractionResult schema defined in models/schemas.py.
