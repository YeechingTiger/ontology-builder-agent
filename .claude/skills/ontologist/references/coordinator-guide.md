# Coordinator Guide

How to process analyzer results, detect conflicts, and execute writes.

## Processing Analyzer Results

After dispatching 5-10 analyzer subagents and collecting all results:

### Step 1: Group by Proposed Parent

Build a map: parent class → list of variables wanting that parent.

```
TemperatureVariable:
  - Tmax (PRISM), Tmin (PRISM), DailyMaxTemp (EPA)
PrecipitationVariable:
  - Ppt (PRISM)
ParticulateMatterVariable:
  - PM25_Total (ACAG), PM25 (EPA)
PM25ComponentVariable:
  - PM25_Sulfate, PM25_Nitrate, PM25_Ammonium, ...
```

If a parent `needs_creation`, check: did multiple analyses propose it? Create it once.

### Step 2: Detect Duplicate/Overlapping Concepts

Look for variables from DIFFERENT sources that describe the SAME concept:

**Signal: Same genus + same differentia but different source**
- Tmax (PRISM) and DailyMaxTemp (EPA) → both are "daily maximum air temperature"
- PM25_Total (ACAG) and PM25 (EPA) → both are "total PM2.5 concentration"

**Decision options:**
1. **Same class, multiple sources** — if truly identical measurement
   - Single class with multiple `dcterms:source` annotations
2. **Sibling classes with skos:exactMatch** — if same concept but different product
   - Different resolutions, methods, or coverages
   - e.g., PRISM Tmax (800m gridded) vs EPA Tmax (point station)
3. **Distinct concepts** — if actually measuring different things despite similar names

Present the overlap to the user and ask which option.

### Step 3: Resolve Hierarchy Conflicts

Multiple analyses might disagree on hierarchy placement:
- Variable A says: "I belong under ClimateVariable"
- Variable B says: "I belong under AtmosphericVariable"
- Are these the same parent with different names? Or genuinely different?

Resolution: Check current ontology state (`get_hierarchy`). Use the existing class if one matches. If neither exists, decide which better represents the genus and create that one.

### Step 4: Plan the Write Order

Writes must happen in dependency order:

```
1. Create top-level domain classes (if needed)
2. Create intermediate group classes
3. Create leaf variable classes
4. Add restrictions to leaf classes
5. Add disjointness between siblings
6. Add cross-references (skos:exactMatch between same-concept siblings)
```

Each `create_class` call immediately updates MCP server state, so the next call can use it as a parent.

### Step 5: Execute and Log

For each class created, log to provenance:
```json
{
  "timestamp": "ISO8601",
  "action": "create",
  "class": "PM25Sulfate",
  "parent": "PM25ComponentVariable",
  "source": "ACAG_V5",
  "external_alignment": "measuresQuality some CHEBI:sulfate",
  "reasoning": "Chemical entity measured by this variable",
  "analyzer_subagent": "subagent-3"
}
```

### Step 6: Validate After Batch

After each batch of 5-10 classes:
- `get_hierarchy()` — does the tree look right?
- `validate_ontology()` — any new errors?
- If something looks wrong, fix it before the next batch.

## Common Conflict Patterns

| Pattern | Example | Resolution |
|---------|---------|------------|
| Same parent proposed twice | Both Tmax and Tmin need TemperatureVariable | Create once, both go under it |
| Same concept, different names | "Tmax" (PRISM) vs "DailyMaxTemp" (EPA) | Ask user: merge or skos:exactMatch? |
| Conflicting parents | One says ClimateVariable, another says WeatherVariable | Check: are these the same? Pick the one matching existing hierarchy |
| Hierarchy depth disagreement | One says direct child of Root, another says needs intermediate | Prefer intermediate if it represents a real concept (7±2 rule) |
| External alignment conflict | Two variables match same external IRI | Both use measuresQuality to the same target — that's fine, not a conflict |

## Batch Size Guidance

- **5-10 variables per batch** is the sweet spot
- Fewer than 5: subagent overhead not worth it, just do it yourself
- More than 10: too many analyses to review at once, conflicts harder to spot
- For 147 variables: ~15 batches of 10. After each batch, the ontology grows and provides better context for the next batch.
