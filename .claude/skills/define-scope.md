# Define Scope

## Purpose
Establish the ontology's scope, purpose, and competency questions before building. This is the first step in any ontology engineering project — it determines what gets built and how to evaluate success.

## When to Use
- Starting a new ontology project
- Adding a new domain to an existing ontology
- User says "build an ontology for X" — run this BEFORE any other skill

## Process

### Step 1: Identify the domain and purpose
Ask the user:
- What domain does this ontology cover?
- Who will use it? (researchers, data engineers, clinicians, software)
- What problem does it solve? (data harmonization, discovery, integration, reasoning)

### Step 2: Write competency questions
Competency questions (CQs) are natural-language questions the ontology must be able to answer. They drive every design decision.

Help the user write 5-15 CQs. Examples for an environmental health ontology:
- CQ1: "What variables measure air quality at census-tract level?"
- CQ2: "Which PRISM variables overlap conceptually with EPA AQS variables?"
- CQ3: "What is the spatial resolution of all precipitation measurements?"
- CQ4: "Which variables come from the USDA FARA dataset?"
- CQ5: "What external ontology classes are equivalent to our climate variables?"

For each CQ, note:
- The classes/properties it requires
- Whether it needs object properties (relationships) or just annotations
- Whether it requires reasoning (transitivity, equivalence)

### Step 3: Choose upper ontology alignment
Recommend an upper ontology based on the domain:
- **BFO (Basic Formal Ontology)**: Standard for biomedical/environmental ontologies (OBO Foundry). Required if the ontology will interoperate with ExO, ENVO, CHEBI, HHEAR.
- **DOLCE**: Alternative philosophical foundation
- **schema.org**: For web-oriented data catalogs
- **None**: For lightweight taxonomies that don't need formal grounding

If BFO is chosen, map the top-level categories:
- Variables/measurements → subclass of `bfo:Quality` or `bfo:InformationContentEntity`
- Datasets → subclass of `bfo:InformationContentEntity`
- Environmental features → subclass of `bfo:MaterialEntity`

### Step 4: Identify external ontologies to reuse
Based on the domain, recommend ontologies to import from:
- Environmental: ENVO, ExO, CHEBI
- Health: HHEAR, EFO, DOID
- Units: UO (Units Ontology), QUDT
- General: IAO (Information Artifact Ontology), OBI (Ontology for Biomedical Investigations)

### Step 5: Define naming conventions
Establish and document:
- IRI pattern (e.g., `http://spacescans.org/ontology/spaceo#CamelCaseClassName`)
- Label conventions (human-readable, no underscores)
- Definition style (genus-differentia: "An X that is Y" or "A type of X characterized by Y")
- Annotation property vocabulary (which standard properties to use)

### Step 6: Document the scope
Output a scope document with:
- Domain and purpose statement
- Target users
- Competency questions (numbered)
- Upper ontology choice
- External ontologies to reuse
- Naming conventions
- Out-of-scope items (explicitly listed)

Save this as `ontology-scope.md` in the project.

## Output
A scope document that serves as the spec for all subsequent ontology work. Every design decision should trace back to a competency question.

## Available MCP Tools
- `get_stats` — check if an ontology already exists
- `get_hierarchy` — inspect existing structure if extending
- `lookup_bioportal`, `lookup_ols` — survey available external ontologies
