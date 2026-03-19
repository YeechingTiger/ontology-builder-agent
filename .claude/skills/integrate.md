# Integrate — Connect to External Ontologies

## Purpose
Align the local ontology with external standards. YOU — the agent — must evaluate each external match semantically. Do not blindly import. Read definitions, understand context, decide with reasoning.

## When to Use
- After adding concepts (Phase 2), to connect them to established ontologies
- User says "align with ENVO", "check for external matches"
- When harmonizing variables across studies

## Core Principle: You Evaluate, Tools Retrieve

The MCP tools (`lookup_bioportal`, `lookup_ols`) return CANDIDATES. They are search results, not answers. You must:
1. Read each candidate's label AND definition
2. Understand whether it's semantically the same, related, or irrelevant
3. Decide the appropriate relationship type
4. Explain your reasoning to the user

## Process

### Step 1: Identify Concepts That Need External Alignment

Call `get_hierarchy` and `get_stats` to understand what's in the ontology.

Not every class needs an external link. Focus on:
- **Domain-level classes** (ClimateVariable, AirQualityVariable) — likely have external counterparts
- **Key measured qualities** (precipitation, temperature, PM2.5) — established concepts in ENVO, CHEBI
- **Chemical entities** (sulfate, nitrate, ammonium) — almost certainly in CHEBI
- **Skip** administrative fields, dataset-specific IDs, composite indices

### Step 2: Search External Ontologies

For each concept to align, call `lookup_bioportal` with:
- The concept label
- Target ontologies appropriate for the domain:
  - Environmental: ENVO, PATO
  - Chemical: CHEBI
  - Exposure: ExO, HHEAR
  - Units: UO
  - General: IAO, OBI

Request enough results to have choices (limit=5 or more).

### Step 3: Evaluate Each Candidate (THIS IS THE CRITICAL STEP)

For EACH candidate returned, you must reason through:

**A. Label analysis:**
- Is the candidate label the same concept, or just a keyword overlap?
- "pressure" ≠ "vapor pressure deficit" (too broad)
- "carbon black" ≈ "black carbon" (same thing, different word order)
- "obsolete air temperature" — the word "obsolete" means this term is deprecated; skip it

**B. Definition analysis:**
- Read the full definition. Does it describe the same phenomenon?
- A generic quality definition ("A physical quality that...") is NOT the same as a specific measurement
- A process definition ("A precipitation process is...") may be related to a measurement of that process

**C. Specificity check:**
- Is the candidate more general? → your concept is a subclass (EXTEND)
- Same specificity? → potential equivalence (REUSE)
- More specific? → the candidate might be a subclass of your concept

**D. Ontology context:**
- What ontology is the candidate from? Is that ontology authoritative for this domain?
- CHEBI is authoritative for chemical entities
- ENVO is authoritative for environmental features and processes
- PATO is for qualities — these are usually more abstract than variables

**E. Decision with explanation:**

Present your analysis:
```
Evaluating external matches for "sulfate component of PM2.5":

1. CHEBI:16189 "sulfate" — "A sulfur oxoanion obtained by deprotonation of sulfuric acid"
   Analysis: This is the chemical entity sulfate. Our concept is specifically the
   sulfate COMPONENT of PM2.5 — it's a measurement of sulfate concentration in air.
   → EXTEND: Make our PM25_Sulfate a subclass that measures this chemical entity.
   → Add: PM25_Sulfate measuresQuality some CHEBI:sulfate

2. ENVO:... "sulfate mineral" — "A mineral composed of sulfate salts"
   Analysis: This is a mineral, not a chemical ion in air. Different domain.
   → REJECT: Not relevant to atmospheric chemistry.

Recommendation: EXTEND from CHEBI:sulfate. Our variable measures sulfate
concentration in PM2.5; CHEBI defines what sulfate IS as a chemical.
```

### Step 4: Execute Decisions

Based on your evaluation:

- **REUSE (owl:equivalentClass):** Call `import_external_class` with link_type="equivalent"
  - Only when the concepts are truly identical in meaning
  - Example: Our "Precipitation" ≡ ENVO "precipitation process" (if both mean the same thing)

- **EXTEND (rdfs:subClassOf):** Call `import_external_class` for the parent, then ensure our class is a subclass
  - When the external concept is a broader category
  - Example: Our "PM25_Sulfate" ⊑ CHEBI:sulfate (our var measures this chemical)

- **RELATED (skos:closeMatch):** Call `add_annotation` with the SKOS property
  - When the concepts are related but describe different aspects
  - Example: Our "Tmax" skos:closeMatch ENVO "air temperature" (related but our variable is a specific daily max measurement)

- **CROSS-STUDY (skos:exactMatch):** Between two local classes from different sources
  - When two variables from different datasets measure the same thing
  - Example: PRISM "Tmax" skos:exactMatch EPA_AQS "DailyMaxTemp"

- **NO MATCH:** Do nothing. Document why no match was appropriate.

### Step 5: Verify

After adding links:
- Call `get_class` on modified classes to verify links are set
- Call `validate_ontology` to check for broken references
- Call `sparql_query` to confirm cross-references:
  ```sparql
  SELECT ?local ?external WHERE {
    ?local owl:equivalentClass ?external .
    FILTER(STRSTARTS(STR(?external), "http://purl.obolibrary.org"))
  }
  ```

## Common Mistakes to Avoid

1. **Taking the first BioPortal result.** Search results are ranked by string matching, not semantic relevance. The best semantic match may be result #3 or #5.

2. **Matching to overly broad concepts.** "pressure" is not "vapor pressure deficit". "environment" is not "food environment". Check specificity.

3. **Ignoring the definition.** Two concepts can have similar labels but completely different meanings in different ontologies.

4. **Using equivalentClass for approximate matches.** equivalentClass means IDENTICAL. If there's any doubt, use skos:closeMatch or rdfs:seeAlso.

5. **Organizing hierarchy by dataset.** The external alignment should reinforce concept-centric structure, not dataset boundaries.

## Available MCP Tools
- `lookup_bioportal` — search BioPortal (returns CANDIDATES for you to evaluate)
- `lookup_ols` — search OLS
- `get_external_class` — fetch full details of a candidate (definition, hierarchy, synonyms)
- `import_external_class` — import with equivalence or seeAlso link
- `add_import` — add owl:imports declaration
- `add_annotation` — add skos:exactMatch, skos:closeMatch, rdfs:seeAlso
- `prefetch_xref` — batch pre-fetch for cache warming (call BEFORE per-concept evaluation)
- `propose_merge` — preview merging two local duplicates
- `execute_merge` — merge two classes
- `validate_ontology` — check for issues after integration
- `sparql_query` — verify cross-references
- `get_class` — verify modifications
- `get_hierarchy` — see full structure
