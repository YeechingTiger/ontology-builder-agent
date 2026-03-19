# Parse PDF Skill

## Purpose
Extract variable definitions from PDF data dictionaries and codebooks.

## Strategy
LLM-native. Read the PDF using Claude's built-in PDF reader.
Extract structured variable metadata from tables and prose.

## Instructions

1. Read the PDF file. Scan for:
   - Tables containing variable names, descriptions, units
   - Sections titled "Variables", "Data Dictionary", "Codebook", "Fields"
   - Structured lists of variable definitions

2. For each variable found, create a VariableExtractionRecord:
   - confidence: estimate based on clarity of extraction
     - Clear table with labeled columns → 0.9-1.0
     - Structured list → 0.7-0.9
     - Extracted from prose → 0.5-0.7
   - raw_context: include surrounding text for disambiguation

3. If the PDF has no extractable text (scanned image), return ExtractionResult with status "failed" and a note explaining the issue.

4. Return ExtractionResult with all extracted variables.

## Important
- V1 only supports text-extractable PDFs
- When uncertain about a variable's unit or type, set to null rather than guessing
- Include raw_context so the Normalizer has additional information

## Available Tools
- Read (for PDF files — Claude can read PDFs natively)

## Output Format
JSON matching the ExtractionResult schema.
