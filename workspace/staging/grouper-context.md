# Grouper Context: SPACESCANS Exposome Ontology

## Goal
Design a hierarchy for an exposome data catalog ontology. Users need to browse and query available variables across 14 environmental/social data sources.

## Design Decisions
- Purpose: B (queryable data catalog with restrictions)
- Ecosystem: OBO Foundry
- Variable modeling: B (classes with restriction axioms)
- External alignment: Maximum reuse (owl:imports)

## Three Exposome Domains (from SPACESCANS project)
1. Natural Environmental Exposome — air quality, climate, UV, greenness, water proximity
2. Built Environment Exposome — walkability, noise, nighttime light, road proximity
3. Social Environment Exposome — neighborhood deprivation, food access, crime, economic activity

## Concept Classification Guide

Not every raw concept should become an ontology class. Classify each as:

### VARIABLE — becomes an OWL class under the hierarchy
Actual measurement/indicator variables that users would search for in a data catalog.
Examples: Daily Maximum Temperature, PM2.5 Total Concentration, NDVI, Walkability Index

### DIMENSION — becomes a value partition class
Values used as restriction fillers (spatial resolution, temporal resolution, unit, demographic group, etc.)
Examples: "Block Group" (SpatialResolution), "Daily" (TemporalResolution), "μg/m³" (Unit)

### IDENTIFIER — exclude from ontology
Geographic IDs, FIPS codes, state/county names. These are data schema metadata, not domain concepts.
Examples: CensusTract, FIPS_ST, STATEFP, GEO_ID

### QUALITY_FLAG — exclude or model as annotation
Data quality indicators, coverage counts, noise flags.
Examples: SummaryQA, DetailedQA, cf_cvg, EMP_NF

### METADATA — exclude from ontology
Administrative fields, year indicators, record layouts.
Examples: YEAR, LFO, CENSTATE

## Hierarchy Structure Requirements
- Root: ExposomeVariable
- Level 1: Three domain classes (Natural, Built, Social)
- Level 2: Source-domain grouping classes (AirQualityVariable, ClimateVariable, etc.) — concept-centric, NOT source-named
- Level 3+: Sub-groupings where needed (e.g., TemperatureVariable, PrecipitationVariable under ClimateVariable)
- Leaves: Individual measurement variables

## Key Naming Rules
- Concept-centric: "AirQualityVariable", NOT "ACAGVariable"
- Source goes in dcterms:source annotation, never in hierarchy
- Siblings at same generality level
- Genus-differentia justification for every grouping class
