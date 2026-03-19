# Capture — Add Concepts to the Ontology

## Purpose
Add concepts (OWL classes) to the ontology. YOU — the agent — must reason about what each concept means, where it belongs, and whether it already exists elsewhere. Do not blindly accept tool results. Think.

## When to Use
- User provides a concept, variable, or term to add
- User says "add X to the ontology"
- Batch importing from a data dictionary

## Process

### Step 1: Understand What This Concept IS

Before calling any tool, reason about the concept:
- What kind of thing is it? A measurement? A quality? A process? An entity?
- What domain does it belong to? Climate? Air quality? Social environment?
- What distinguishes it from similar concepts? (genus-differentia)

For example, "lapophalf" is not just a variable name. Think:
- It measures FOOD ACCESS (the quality)
- Specifically: POPULATION COUNT (the measurement type)
- At a DISTANCE THRESHOLD of 0.5 miles (the parameter)
- For ALL POPULATION demographics (no filter)
- This means it belongs under FoodAccess > DistanceBasedAccess, NOT under a "FARA" dataset category.

**The hierarchy is concept-centric, not dataset-centric.** A temperature variable from PRISM and a temperature variable from ERA5 are both TemperatureVariables — they are siblings under the same parent, differentiated by source annotation. The source is metadata, not hierarchy.

### Step 2: Check for Duplicates

Call `search_classes` (exact match) and `find_similar` (threshold 0.3).

READ the results. Don't just check if the list is empty. For each result:
- Is this actually the same concept, or just a similar name?
- "PM25" and "PM25_Total" might be the same thing from different sources
- "Temperature" (a domain group) and "Tmax" (a specific variable) are NOT duplicates

If a genuine duplicate exists: present it to the user and ask — merge, add as alias (skos:altLabel), or create separately?

### Step 3: Cross-Reference External Ontologies

Call `lookup_bioportal` with the concept label. Target ontologies relevant to the domain.

**YOU MUST READ AND EVALUATE EVERY RESULT.** Do not take the first result. For each candidate returned by BioPortal:

1. **Read the candidate's label.** Is it the same concept or just a keyword overlap?
   - "pressure" is NOT a match for "vapor pressure deficit" — it's far too general
   - "precipitation process" IS a reasonable match for "precipitation" — same domain concept

2. **Read the candidate's definition.** Does it describe the same thing?
   - If the query is "daily maximum air temperature" and the candidate definition says "A physical quality of thermal energy" — that's a generic quality, not a measurement. It's related but not equivalent.
   - If the candidate definition says "The highest temperature recorded in a 24-hour period" — that's a strong match.

3. **Check specificity.** Is the candidate more general or more specific than your concept?
   - More general → consider making your concept a SUBCLASS (extend), not equivalentClass
   - Same level → consider equivalentClass or exactMatch
   - More specific → your concept might be the parent

4. **Decide the action:**
   - **REUSE (equivalentClass):** The external class means exactly the same thing. Be strict — only for true semantic equivalence.
   - **EXTEND (subClassOf):** The external class is a broader category. Create your concept as a subclass.
   - **SEE ALSO (seeAlso/closeMatch):** Related concept but not the same. Common for cross-domain references.
   - **NO MATCH:** None of the candidates are relevant. Create independently.

Present your reasoning to the user:
```
BioPortal results for "vapor pressure deficit":
  1. "pressure" (PATO:0001025) — "A physical quality... force per unit area"
     → REJECT: This is generic physical pressure, not atmospheric VPD. Too broad.
  2. "decreased pressure" (PATO:...) — "A pressure which is lower..."
     → REJECT: Still generic pressure, not VPD specifically.

  Recommendation: CREATE independently. No suitable external match.
  VPD is a specific atmospheric measurement not well-represented in current ontologies.
```

### Step 4: Determine Hierarchy Placement

Call `get_hierarchy` to see the current tree structure.

**Think about where this concept logically belongs:**
- What is its genus (parent concept)?
- If the concept is "Tmax" (daily max temperature) from PRISM:
  - It IS-A TemperatureVariable (genus)
  - It measures air temperature specifically (differentia: air, not soil/water)
  - If another source also has max temperature, they should be siblings

**Do NOT organize by dataset.** Two temperature variables from different sources go under the same TemperatureVariable parent:
```
WRONG:                          RIGHT:
PRISM_Variables                 ClimateVariable
  Tmax                            TemperatureVariable
EPA_Variables                       Tmax [source: PRISM]
  DailyMaxTemp                      DailyMaxTemp [source: EPA_AQS]
                                      → skos:exactMatch between them
```

If a suitable parent doesn't exist, create an intermediate grouping class first. Ask the user to confirm the placement.

### Step 5: Create the Class

Call `create_class` with:
- **label:** CamelCase, concept-based name (not dataset-specific)
- **definition:** Clear genus-differentia definition
- **parent_iri:** The concept parent (NOT a dataset parent)
- **source:** As annotation only (dcterms:source)
- **original_name:** The variable name from the original data dictionary

If two variables from different sources represent the same concept, they should be the SAME class with multiple source annotations, or separate classes linked by skos:exactMatch.

### Step 6: Add Restrictions (if applicable)

After creating the class, add OWL restrictions that formalize its meaning:
- `hasSpatialResolution some CensusTract` — where applicable
- `hasTemporalResolution some Daily`
- `measuresQuality some AirQuality`
- `hasUnit some MicrogramPerCubicMeter`
- `derivedFrom some PRISM_Dataset`

These make the ontology queryable and reasoner-friendly.

### Step 7: Verify and Report

Call `get_class` to confirm. Report to the user:
- What was created and why
- Where it was placed and the reasoning
- Any cross-references added and why
- Any cross-references rejected and why

## Key Principles

1. **YOU reason, tools retrieve.** BioPortal returns candidates — YOU evaluate them semantically.
2. **Concept-centric hierarchy.** Source is metadata, not structure.
3. **Be strict with equivalentClass.** Only for true semantic identity.
4. **Explain your decisions.** The user should see your reasoning, not just the outcome.
5. **Same concept from different sources = same class or skos:exactMatch.** Not separate branches.

## Available MCP Tools
- `search_classes` — find existing local classes
- `find_similar` — fuzzy duplicate detection
- `lookup_bioportal` — search BioPortal (returns candidates for YOU to evaluate)
- `lookup_ols` — search OLS
- `get_external_class` — get full details of an external class (definition, hierarchy)
- `import_external_class` — import with equivalence/seeAlso link
- `create_class` — create a new OWL class
- `add_annotation` — add metadata
- `add_restriction` — add OWL axioms
- `get_hierarchy` — see current ontology structure
- `get_class` — verify creation
