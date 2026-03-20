# Ontology Design Decisions

Date: 2026-03-20
Project: SPACESCANS Exposome Data Catalog Ontology

1. Purpose: B (queryable data catalog) — hierarchy with properties and restrictions, SPARQL-queryable dimensions
2. Primary consumer: Humans (browsing in Protégé, BioPortal)
3. Ecosystem: OBO Foundry (BFO upper ontology, opaque numeric IRIs, reuse ENVO/CHEBI/etc.)
4. Variable modeling: B (variables as classes with restriction axioms for each dimension)
5. External alignment: A (maximum reuse — owl:imports, owl:equivalentClass for strong matches)

## Competency Questions

|/Users/xinghe/Desktop # | Question | SPARQL |
|---|----------|--------|
| CQ1 | What variables are available at tract-level resolution? | `SELECT ?v WHERE { ?v spaceo:hasSpatialResolution spaceo:TractLevel }` |
| CQ2 | What variables have daily temporal resolution? | `SELECT ?v WHERE { ?v spaceo:hasTemporalResolution spaceo:Daily }` |
| CQ3 | What data sources cover a given year range? | `SELECT ?s WHERE { ?s spaceo:hasTemporalCoverage ?tc . FILTER(?tc >= "2008"^^xsd:gYear) }` |
| CQ4 | What are all PM2.5 component variables? | `SELECT ?v WHERE { ?v rdfs:subClassOf spaceo:PM25ComponentVariable }` |
| CQ5 | What variables measure air quality vs climate vs social environment? | `SELECT ?v ?domain WHERE { ?v rdfs:subClassOf ?domain . ?domain rdfs:subClassOf spaceo:ExposomeVariable }` |
| CQ6 | Which variables come from a specific data source? | `SELECT ?v WHERE { ?v spaceo:hasSource spaceo:PRISM }` |
| CQ7 | What unit is a given variable measured in? | `SELECT ?u WHERE { spaceo:PM25Concentration spaceo:hasUnit ?u }` |
| CQ8 | What environmental quality does a variable measure? | `SELECT ?q WHERE { spaceo:PM25Concentration spaceo:measuresQuality ?q }` |
| CQ9 | What variables are available for polygon vs raster buffer approach? | `SELECT ?v WHERE { ?v spaceo:hasSpatialMethod spaceo:PolygonBased }` |
| CQ10 | What are all variables in the Natural Environmental Exposome? | `SELECT ?v WHERE { ?v rdfs:subClassOf+ spaceo:NaturalEnvironmentalExposomeVariable }` |

## Dimension Properties (Required for Purpose B)

| Property | Domain | Range | Purpose |
|----------|--------|-------|---------|
| hasSpatialResolution | ExposomeVariable | SpatialResolution | CQ1, CQ9 |
| hasTemporalResolution | ExposomeVariable | TemporalResolution | CQ2 |
| hasTemporalCoverage | DataSource | xsd:gYear | CQ3 |
| hasSource | ExposomeVariable | DataSource | CQ6 |
| hasUnit | ExposomeVariable | MeasurementUnit | CQ7 |
| measuresQuality | ExposomeVariable | (external class) | CQ8 |
| hasSpatialMethod | ExposomeVariable | SpatialMethod | CQ9 |
| hasDemographicGroup | FoodAccessVariable | DemographicGroup | FARA dimensions |
| hasAccessDistance | FoodAccessVariable | AccessDistance | FARA dimensions |
| hasMeasureType | ExposomeVariable | MeasureType | Count/Share/Flag |

## Value Partitions (Closed Sets)

- **SpatialResolution**: BlockGroup, Tract, County, ZCTA5, Raster1km, Raster250m, Raster500m, Raster800m, Vector
- **TemporalResolution**: Daily, Biweekly, SixteenDay, Annual, Static
- **DemographicGroup**: TotalPopulation, LowIncomePopulation, Children, Seniors, AsianPopulation, BlackPopulation, HispanicPopulation, WhitePopulation, SNAPPopulation, ...
- **AccessDistance**: HalfMile, OneMile, TenMiles, TwentyMiles
- **MeasureType**: Count, Share, Flag, Index, Rate, Radiance, Distance
- **SpatialMethod**: PolygonBased, RasterBased, VectorBased
- **ExposomeDomain**: NaturalEnvironmental, BuiltEnvironment, SocialEnvironment

## Data Sources (14)

| Source | Domain | Resolution | Temporal | Key Variables |
|--------|--------|-----------|----------|---------------|
| ACAG V5 | Air Quality | ~1km raster | Biweekly | PM2.5, BC, dust, NH4, NO3, OM, SO4, SS |
| FAQSD | Air Quality | Tract | Daily | Ozone (8hr max), PM2.5 (daily avg) |
| PRISM | Climate | 800m raster | Daily | Precip, Tmax/min/mean, VPD, RH, Heat Index |
| TEMIS | UV Radiation | Global raster | Daily | UV doses (DNA-damage, erythemal, vitamin-D) |
| MODIS NDVI | Greenness | 250m raster | 16-day | NDVI (Terra+Aqua blended) |
| VIIRS NTL | Light/Noise | ~500m raster | Annual | Nighttime radiance |
| DOT Noise | Light/Noise | ~270m raster | Static | L50 dBA: existing, impact, natural |
| NHDPlus HR | Proximity | Vector | Static | Dist. to flowlines, waterbodies, coastline |
| NDI (ACS) | Social | Block Group | Annual | Neighborhood Deprivation Index |
| EPA Walkability | Built Env | Block Group | Static | National Walkability Index |
| USDA FARA | Food Access | Tract | Annual | 64 food access variables + flags |
| FBI UCR | Social | County | Annual | 8 crime rates |
| Census CBP/ZBP | Social | County/ZCTA5 | Annual | Business establishment counts |
| TIGER Roads | Proximity | Vector | Annual | Distance to primary/secondary roads |

These decisions guide all subsequent ontology work.
