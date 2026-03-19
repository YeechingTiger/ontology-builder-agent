# Model — Structure Concepts Formally

## Purpose
Design and build the OWL class hierarchy, object properties, restrictions, and disjointness axioms. YOU — the agent — must reason about how concepts relate to each other. The hierarchy reflects what things ARE, not where data came from.

## When to Use
- After capturing concepts, to organize them into a formal structure
- User says "organize these", "build the hierarchy", "how should these be structured?"
- When restructuring an existing hierarchy that's too flat, too deep, or dataset-centric

## The Fundamental Rule: Concept-Centric, Not Dataset-Centric

**The hierarchy represents WHAT things are, not WHERE they came from.**

```
WRONG (dataset-centric):            RIGHT (concept-centric):

PRISM_Variables                     ClimateVariable
  Tmax                                TemperatureVariable
  Ppt                                   Tmax [source: PRISM]
EPA_Variables                           DailyMaxTemp [source: EPA_AQS]
  DailyMaxTemp                            → skos:exactMatch
  PM25                              AirQualityVariable
ACAG_Variables                        ParticulateMatter
  PM25_Sulfate                          PM25 [source: EPA_AQS]
                                        PM25_Total [source: ACAG_V5]
                                          → same concept, different granularity
                                        PM25_Sulfate [source: ACAG_V5]
```

Source is recorded in `dcterms:source` annotation. It's metadata, not structure.

## Process

### Step 1: Analyze the Concepts

Before creating any class, look at all the concepts you have and THINK:

**Group by domain knowledge, not by source file:**
- What domains are represented? (climate, air quality, food access, walkability...)
- Within each domain, what are the natural sub-groups?
- Climate → Temperature, Precipitation, Humidity, Solar radiation
- Air quality → Particulate matter, Gaseous pollutants, Volatile organics
- Food access → Distance-based measures, Income indicators, Demographics

**Identify the genus-differentia structure:**
- Each subclass should differ from its siblings by ONE distinguishing characteristic
- "Tmax" and "Tmin" differ by: max vs min (differentia = aggregation method)
- "PM25_Sulfate" and "PM25_Nitrate" differ by: chemical component

**Look for patterns:**
- Do many variables follow the same template? (e.g., FARA: population × demographic × distance)
- If yes → use a design pattern, not manual one-by-one creation

### Step 2: Design the Upper Hierarchy

Call `get_hierarchy` to see what exists already.

Propose a structure. Think through it:
```
ExposomeVariable
  NaturalEnvironmentVariable
    ClimateVariable
      TemperatureVariable      ← genus: measures temperature
      PrecipitationVariable    ← genus: measures precipitation
      HumidityVariable         ← genus: measures moisture/VPD
      SolarRadiationVariable   ← genus: measures solar input
    AirQualityVariable
      ParticulateMatter        ← genus: measures particles
      GaseousPollutants        ← genus: measures gas-phase pollutants
  BuiltEnvironmentVariable
    WalkabilityVariable
      LandUseDensity
      StreetDesign
      TransitAccess
  SocialEnvironmentVariable
    FoodAccessVariable
      DistanceBasedAccess
      IncomeIndicators
      DemographicCounts
```

Present this to the user. Explain WHY each grouping exists. Ask for confirmation.

### Step 3: Create Properties

Think about what relationships exist between concepts:

| Property | Meaning | Example |
|----------|---------|---------|
| `measuresQuality` | What quality does this variable measure? | PM25 measuresQuality some AirQuality |
| `hasUnit` | What unit is it measured in? | Tmax hasUnit some DegreeCelsius |
| `hasSpatialResolution` | At what spatial grain? | PM25 hasSpatialResolution some Grid1km |
| `hasTemporalResolution` | At what time step? | Tmax hasTemporalResolution some Daily |
| `derivedFrom` | Which dataset produced it? | Tmax derivedFrom some PRISM_Dataset |
| `hasComponent` | Part-whole for composite measures | PM25_Total hasComponent some PM25_Sulfate |

Create properties with `create_property` BEFORE adding restrictions.

### Step 4: Add Restrictions

For each leaf class (actual variable), add restrictions that formalize its meaning:

```
PM25_Sulfate
  ⊑ ParticulateMatter
  ⊓ measuresQuality some Sulfate
  ⊓ hasUnit some MicrogramPerCubicMeter
  ⊓ hasSpatialResolution some Grid1km
  ⊓ hasTemporalResolution some Annual
  ⊓ derivedFrom some ACAG_V5_Dataset
```

Use `add_restriction` for each axiom.

### Step 5: Add Disjointness

Sibling classes that represent mutually exclusive categories should be declared disjoint:

```
DisjointClasses(TemperatureVariable, PrecipitationVariable, HumidityVariable, SolarRadiationVariable)
DisjointClasses(NaturalEnvironmentVariable, BuiltEnvironmentVariable, SocialEnvironmentVariable)
```

Use `add_disjoint` with a list of sibling IRIs.

### Step 6: Handle Same-Concept-Different-Source

When two sources have the same concept:

**Option A: Single class, multiple source annotations**
- If the variables are truly identical

**Option B: Separate classes with skos:exactMatch**
- If the variables differ in resolution, methodology, or coverage
- PRISM Tmax (800m, 1895-present) vs ERA5 Tmax (31km, 1979-present)
- Both are max temperature, but different products
- Create both under same parent, link with `skos:exactMatch`

### Step 7: Validate Structure

After building:
- Call `get_hierarchy` — check the tree looks sensible
- Call `validate_ontology` — check for orphans, missing labels
- Look for problems:
  - Any group with >15 direct children? → needs sub-grouping
  - Any branch >5 levels deep? → may be over-nested
  - Any dataset-named classes in the hierarchy? → restructure to concept-centric

## Available MCP Tools
- `create_class`, `create_property`, `add_restriction`, `add_disjoint`
- `apply_pattern`, `create_value_partition`
- `get_hierarchy`, `get_children`, `update_class`
- `validate_ontology`, `get_stats`
