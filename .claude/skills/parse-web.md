# Parse Web Skill

## Purpose
Extract variable metadata from web documentation pages and REST API endpoints.

## Strategy
Hybrid. Fetch web content, then Claude extracts structured data.

## Instructions

1. For REST API endpoints (e.g., ArcGIS REST):
   - Fetch the endpoint URL
   - Parse the JSON/HTML response for field definitions
   - Extract: field name, alias/description, data type, string length

2. For web documentation pages:
   - Fetch the page content
   - Identify variable tables, definition lists, or structured descriptions
   - Extract variable metadata

3. For each variable, create a VariableExtractionRecord:
   - confidence: 0.8-1.0 for structured API responses, 0.6-0.8 for web page extraction
   - raw_context: include relevant surrounding text

4. Filter out administrative/system fields:
   - Skip: OBJECTID, Shape, Shape_Length, Shape_Area, geometry fields
   - Skip: fields that are clearly identifiers only (FIPS codes) unless they have analytical meaning

## Available Tools
- WebFetch (for fetching web pages)
- Bash (for curl/API calls if needed)

## Output Format
JSON matching the ExtractionResult schema.
