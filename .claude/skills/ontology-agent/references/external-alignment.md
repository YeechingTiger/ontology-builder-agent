# External Alignment Guide

How to evaluate cross-references from BioPortal and OLS. This is where most mistakes happen — blindly taking the first search result produces garbage mappings.

## The Evaluation Process

When `lookup_bioportal` or `lookup_ols` returns candidates, evaluate EACH one:

### Step 1: Read the Label

Is this actually the same concept, or just a keyword overlap?

| Query | Candidate | Verdict |
|-------|-----------|---------|
| "vapor pressure deficit" | "pressure" (PATO) | REJECT — too broad, generic physical quality |
| "precipitation" | "precipitation process" (ENVO) | CONSIDER — same domain concept |
| "black carbon" | "carbon black" (CHEBI) | ACCEPT — same thing, reversed word order |
| "air temperature" | "obsolete air temperature" (ENVO) | REJECT — deprecated term |
| "sulfate" | "sulfate" (CHEBI) | ACCEPT — exact match |
| "food access" | "food" (ENVO) | REJECT — "food" alone is not "food access" |

### Step 2: Read the Definition

The label might match but the definition describes something different:

- "temperature" (PATO) = "A physical quality of thermal energy of a system" → This is a generic QUALITY, not a measurement variable. Your TemperatureVariable measures this quality, but IS NOT this quality.
- "precipitation" (ENVO) = "A process in which water falls from clouds" → This is a PROCESS. Your PrecipitationVariable measures this process. The relationship is `measuresQuality`, not `equivalentClass`.

### Step 3: Check Specificity

Is the candidate more general, equally specific, or more specific?

| Relationship | What to do | Axiom |
|-------------|------------|-------|
| Candidate = same concept | `owl:equivalentClass` | Only if truly identical in meaning |
| Candidate = broader | Make your class a subclass | `rdfs:subClassOf` the external class |
| Candidate = narrower | The external class might be your subclass | Rare — usually you'd use `skos:narrowMatch` |
| Candidate = related | Reference link | `skos:closeMatch` or `rdfs:seeAlso` |
| Candidate = measured quality | Your variable measures it | `measuresQuality some ExternalClass` |

**The "measuresQuality" pattern is important.** Your variables are often MEASUREMENTS OF things that external ontologies define. PM2.5 the chemical entity (CHEBI) is not the same as PM2.5 the measurement variable. The relationship is: `PM25Variable measuresQuality some CHEBI:PM2.5`.

### Step 4: Decide and Explain

Present your analysis to the user:

```
BioPortal results for "vapor pressure deficit":
  1. "pressure" (PATO:0001025) — "A physical quality... force per unit area"
     → REJECT: Generic physical pressure, not atmospheric VPD.
  2. "decreased pressure" (PATO:...) — "A pressure which is lower..."
     → REJECT: Still generic pressure, not VPD.

  Recommendation: CREATE independently. VPD is a specific atmospheric
  measurement not well-represented in current ontologies.
```

## Common Mistakes

1. **Taking the first result.** BioPortal ranks by string match, not semantic relevance. Result #3 might be the best match.

2. **Using equivalentClass for approximate matches.** equivalentClass means LOGICALLY IDENTICAL. If there's any conceptual gap, use skos:closeMatch instead.

3. **Matching variables to qualities.** Your temperature VARIABLE is not the same as the QUALITY of temperature. One is an information artifact, the other is a physical property.

4. **Ignoring "obsolete" terms.** Some ontologies mark deprecated terms. Always skip these.

5. **Matching to the wrong granularity.** "sulfate component of PM2.5" should not match just "sulfate ion" — the component is a specific measurement, the ion is a chemical entity.

## When NOT to Cross-Reference

Not every class needs an external link:
- Administrative fields (CensusTract, State, County) — not ontology concepts
- Dataset-specific flags (HUNVFlag, LILATracts_1And10) — too specific
- Composite indices (NatWalkInd) — typically unique to their source

Focus cross-referencing on domain-level concepts and measured qualities.
