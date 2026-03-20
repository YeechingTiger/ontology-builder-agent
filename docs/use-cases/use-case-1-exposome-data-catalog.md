# Use Case 1: Exposome Data Catalog Ontology

## Objective

Build a queryable data catalog ontology for the SPACESCANS project's environmental health exposome datasets, enabling researchers to discover available variables by domain, spatial resolution, temporal resolution, and data source.

## Input

14 public data sources covering 3 exposome domains:

| Domain | Sources | Key Variables |
|--------|---------|---------------|
| Natural Environment | ACAG V5, FAQSD, PRISM, TEMIS, MODIS NDVI | PM2.5 components, ozone, temperature, precipitation, UV doses, NDVI |
| Built Environment | EPA Walkability, DOT Noise, VIIRS NTL, TIGER Roads | Walkability index, transportation noise, nighttime light, road proximity |
| Social Environment | NDI/ACS, USDA FARA, FBI UCR, Census CBP/ZBP | Deprivation index, food access, crime rates, business counts |

No pre-existing data dictionaries were available. The agent searched official documentation websites for each source and extracted variable lists automatically.

## Design Decisions

| Choice | Decision | Rationale |
|--------|----------|-----------|
| Purpose | B (queryable catalog) | Users need to query by resolution, unit, source |
| Consumer | Humans (Protege, BioPortal) | Browsing the data catalog |
| Ecosystem | OBO Foundry | Biomedical/environmental domain |
| Variable modeling | B (decomposed with restrictions) | Dimensions queryable via SPARQL |
| External alignment | A (maximum reuse, owl:imports) | Formal interop with ENVO, CHEBI |

## Competency Questions

1. What variables are available at tract-level resolution?
2. What variables have daily temporal resolution?
3. What are all PM2.5 component variables?
4. What variables measure air quality vs climate vs social environment?
5. Which variables come from a specific data source?
6. What food access variables cover the Asian population at 1-mile distance?

## Process

### Step 1: Ingest (automated)

The agent dispatched 4 parallel ingester sub-agents that searched the web for official documentation:

```
Agent 1: USDA FARA → 149 concepts (slides claimed 64)
Agent 2: PRISM → 11 concepts (RH and Heat Index are derived, not native)
Agent 3: ACAG V5 → 10 concepts (found biomass burning + uncertainty vars)
Agent 4: EPA Walkability + DOT Noise + NDI → 109 concepts
```

Second batch: TEMIS (13), MODIS (12), VIIRS (8), NHDPlus (70), FAQSD (12), FBI UCR (18), Census CBP (38), TIGER Roads (14)

**Total: 464 raw concepts from 14 sources.**

### Step 2: Classify and Scaffold

The grouper agent classified all 464 concepts:
- 333 VARIABLE (become OWL classes)
- 48 IDENTIFIER (excluded — FIPS codes, GEOIDs)
- 54 METADATA (excluded — admin fields)
- 25 QUALITY_FLAG (excluded)

Designed a 3-tier hierarchy with ~50 grouping classes, presented for human approval.

### Step 3: Build Value Partitions

Created 7 closed dimension sets with mutual disjointness:
- SpatialResolution (12 values: BlockGroup through Vector)
- TemporalResolution (9 values: Daily through Static)
- MeasurementUnit (29 values)
- DemographicGroup (13 values)
- AccessDistance (8 values)
- MeasureType (11 values)
- NoiseSourceType (6 values)

### Step 4: Create Properties and Leaf Variables

7 object properties created (hasSpatialResolution, hasTemporalResolution, hasUnit, hasMeasureType, hasDemographicGroup, hasAccessDistance, hasNoiseSource).

Leaf variables created with restrictions, e.g.:
```
PM25TotalConcentration
  subClassOf PM25TotalConcentrationVariable
  subClassOf hasSpatialResolution some Raster1km
  subClassOf hasTemporalResolution some Biweekly
  subClassOf hasUnit some MicrogramsPerCubicMeter
  subClassOf hasMeasureType some Concentration
```

## Output

- OWL ontology (Turtle format): `ontology-builder-mcp/data/ontology.ttl`
- Human-readable catalog: `ontology-builder-mcp/data/catalog.md`
- Full provenance: `workspace/decisions.yaml`
- Resumable state: `workspace/status.yaml`

## Key Findings

1. **Slide numbers were wrong.** The presentation claimed 543 variables from 9 sources. Actual documentation revealed 464 concepts from 14 sources, with 333 being true variables.
2. **Data dictionaries had to be found.** No pre-existing variable lists were available. The agent searched official documentation for each source.
3. **Context matters.** The same variable name (e.g., "PM2.5") means different things across sources (ACAG: satellite-derived, FAQSD: model-interpolated). Source-level metadata preserves this distinction.
4. **Dimensions are queryable.** With Purpose B, users can query "find all variables at daily tract-level resolution" — not possible with a simple taxonomy.

## SPARQL Example

```sparql
# Find all air quality variables at tract level with daily resolution
SELECT ?var ?label WHERE {
  ?var rdfs:subClassOf+ spaceo:AirQualityVariable .
  ?var rdfs:label ?label .
  ?var rdfs:subClassOf [
    a owl:Restriction ;
    owl:onProperty spaceo:hasSpatialResolution ;
    owl:someValuesFrom spaceo:Tract
  ] .
  ?var rdfs:subClassOf [
    a owl:Restriction ;
    owl:onProperty spaceo:hasTemporalResolution ;
    owl:someValuesFrom spaceo:Daily
  ] .
}
```
