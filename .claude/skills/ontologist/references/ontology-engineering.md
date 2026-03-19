# Ontology Engineering Guide

How to design sound OWL class hierarchies, properties, restrictions, and disjointness axioms.

## Hierarchy Design

### The 7±2 Rule
Each class should have roughly 3-12 direct children. More than 15 children means the parent is too broad — introduce sub-groups. Fewer than 2 children means the intermediate class may be unnecessary.

### Genus-Differentia
Every subclass should differ from its siblings by ONE distinguishing characteristic:
- Tmax and Tmin differ by: aggregation method (max vs min)
- PM25_Sulfate and PM25_Nitrate differ by: chemical component
- ClimateVariable and AirQualityVariable differ by: what domain they measure

If you can't state the differentia clearly, the hierarchy might be wrong.

### Grouping Principles

Group by WHAT things are, not WHERE they came from:

**By domain:** NaturalEnvironment > Climate > Temperature
**By measurement type:** ParticulateMatter > PM25_Total, PM25_Sulfate
**By characteristic measured:** DistanceBasedAccess > HalfMile, OneMile

NEVER by dataset: ~~PRISM_Variables~~, ~~FARA_Variables~~

### Recognizing Patterns

FARA has 100+ variables that follow: `[demographic] population [distance] from supermarket`
- This is a PATTERN, not 100 independent concepts
- Create: FoodAccessMeasurement with axes: Demographic × DistanceThreshold
- Use value partitions for the axes and restrictions on the variables

## Object Properties

Standard properties for exposome/environmental ontologies:

| Property | Domain → Range | Purpose |
|----------|---------------|---------|
| `measuresQuality` | Variable → Quality | What phenomenon is measured |
| `hasUnit` | Variable → Unit | Measurement unit |
| `hasSpatialResolution` | Variable → SpatialResolution | Spatial grain |
| `hasTemporalResolution` | Variable → TemporalResolution | Time step |
| `derivedFrom` | Variable → Dataset | Provenance |
| `hasComponent` | CompositeVar → Variable | Part-whole |

Create properties BEFORE adding restrictions that use them.

## OWL Restrictions

### When to Use Each Type

| Restriction | Meaning | Example |
|-------------|---------|---------|
| `some` (∃) | At least one value from this class | PM25 measuresQuality **some** AirQuality |
| `only` (∀) | All values must be from this class | Thermometer hasUnit **only** TemperatureUnit |
| `exactly N` | Exactly N values | MonitoringSite hasLocation **exactly 1** Point |
| `min N` | At least N values | CompositeIndex hasComponent **min 2** Variable |
| `max N` | At most N values | SimpleVar hasComponent **max 0** Variable |

`some` is the most common. Use `only` sparingly — it's a universal restriction and can have unexpected consequences with the open-world assumption.

### Restriction Patterns for Variables

Every leaf variable should have restrictions that answer:
1. What does it measure? → `measuresQuality some X`
2. What unit? → `hasUnit some UnitClass`
3. What spatial grain? → `hasSpatialResolution some Resolution`
4. What time step? → `hasTemporalResolution some Resolution`
5. Where from? → `derivedFrom some DatasetClass`

## Disjointness

Declare sibling classes disjoint when they represent mutually exclusive categories:
- `DisjointClasses(NaturalEnv, BuiltEnv, SocialEnv)` — a variable can't be all three
- `DisjointClasses(Temperature, Precipitation, Solar, VaporPressure)` — a measurement type
- `DisjointClasses(CensusTract, County, Grid800m, Grid1km)` — spatial resolutions

This helps the reasoner catch misplaced classes.

## Value Partitions

For closed sets of categorical values, use value partitions:
- SpatialResolution: {CensusTract, CensusBlockGroup, County, Grid800m, Grid1km, Grid4km}
- TemporalResolution: {SubDaily, Daily, Monthly, Annual, Static}
- Demographic: {AllPopulation, LowIncome, Children, Seniors, ...}

Use `create_value_partition` MCP tool. This creates the parent class + individual instances + owl:oneOf closure.

## Design Patterns

The MCP server has 4 reusable pattern templates:
- `measurement` — variable + quality + unit restrictions
- `value-partition` — closed enum of categorical values
- `spatial-temporal` — variable + spatial + temporal resolution
- `provenance` — variable + source dataset

Use `apply_pattern` to instantiate these instead of manually creating each class + restriction. This reduces errors and ensures consistency.
