# Scope — Phase 1: Define Ontology Boundaries

## Purpose
Define what the ontology should answer, its domain boundaries, competency questions, and target external ontologies for alignment. This is the first phase of any ontology project.

## When to Use
- Starting a new ontology or a new domain area
- User says "define the scope", "what should this ontology cover?", "competency questions"
- User provides a data dictionary, paper, or domain description and wants to plan coverage

## Process

### Step 1: Identify the Domain
Ask the user (or extract from provided materials):
- **Domain:** What real-world domain does this ontology describe?
- **Purpose:** What questions should the ontology answer?
- **Audience:** Who will use it (researchers, data systems, policy)?

### Step 2: Draft Competency Questions (CQs)
Competency questions are natural-language questions the ontology must be able to answer. Draft 5-15 CQs based on the domain.

Format each CQ as:
```
CQ-01: What environmental exposures are measured at census-tract resolution?
CQ-02: Which variables come from the ACAG dataset?
```

Present CQs to user for review. Iterate until approved.

### Step 3: Identify Target External Ontologies
Use these MCP tools to find relevant external ontologies:
- `lookup_bioportal` — search BioPortal for domain-relevant ontologies
- `lookup_ols` — search OLS for complementary ontologies

Recommend 2-5 external ontologies for alignment (e.g., ENVO, CHEBI, EFO, PATO, UO).

### Step 4: Define Naming Conventions
Establish and document:
- **Class naming:** CamelCase (e.g., `AirQualityIndex`)
- **Property naming:** lowerCamelCase (e.g., `hasUnit`, `measuresQuality`)
- **Namespace:** confirm base IRI (default: `http://spacescans.org/ontology/spaceo#`)
- **Annotation requirements:** every class needs rdfs:label, skos:definition, dcterms:created

### Step 5: Create Top-Level Skeleton
Using `create_class`, create 3-7 top-level classes that partition the domain:
- Call `get_hierarchy` to verify the skeleton looks correct
- Call `validate_ontology` to check for missing labels/definitions

### Output
Present to the user:
1. Domain statement (1-2 sentences)
2. Numbered competency questions
3. List of target external ontologies with rationale
4. Naming convention summary
5. Top-level class hierarchy

## Available MCP Tools
- `create_class` — create OWL classes for the skeleton
- `get_hierarchy` — inspect current class tree
- `validate_ontology` — check for missing annotations
- `search_classes` — check if concepts already exist
- `lookup_bioportal` — find relevant external ontologies
- `lookup_ols` — find relevant external ontologies
- `get_stats` — ontology statistics
