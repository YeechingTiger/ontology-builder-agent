# Scope Conversation Guide

How to walk the user through design decisions interactively. Ask ONE question at a time. Don't dump all 5 choices at once.

## Conversation Flow

### Opening

Start with context:

> "Before we build anything, I need to understand what you need. I'll ask you 5 quick questions — each one shapes how the ontology gets built. There are no wrong answers, just trade-offs."

If the user seems impatient ("just build it"), explain:

> "These decisions affect every class I create. If I guess wrong, we'd have to rebuild. 5 minutes now saves hours later."

### Question 1: Purpose

Ask:

> "What do you need this ontology to do?
>
> **A) Organized catalog** — browse and find concepts by category. Like a table of contents.
> **B) Queryable catalog** — ask questions like 'what variables are measured in μg/m³ at daily resolution?' and get precise answers.
> **C) Reasoning engine** — automatically classify new concepts and detect inconsistencies.
>
> Most data science projects need B. Which fits yours?"

Record the answer. If they're unsure, recommend B and explain why:
> "B gives you SPARQL queryability without the complexity of full reasoning. You can always upgrade to C later."

### Question 2: Variable Modeling

This is the most important technical question. Explain with a concrete example:

> "When I add a variable like 'low access population at half mile from supermarket', I can represent it in different ways:
>
> **A) Single class with a descriptive name:**
> `Number_of_Low_Access_Population_at_Half_Mile` — simple, easy to browse.
> But you can't search 'find all half-mile measures' without text matching.
>
> **B) Class + structured properties:**
> `LowAccessPopulationHalfMile` with formal links:
> → distance = HalfMile, demographic = AllPopulation, measure = Count
> You CAN search by any dimension. More work to build.
>
> **C) Instance of a pattern:**
> `lapophalf` as a data record of type `FoodAccessMeasurement`.
> Most flexible, like a database row. But mixes schema and data.
>
> Which style? A is simplest. B is most useful for cross-study comparison. C is most database-like."

If they chose Purpose=A, recommend Variable Modeling=A.
If they chose Purpose=B, recommend Variable Modeling=B.
If they chose Purpose=C, recommend Variable Modeling=B or C.

### Question 3: Quality/Phenomenon Layer

> "Should the ontology have a separate layer for the THINGS being measured (temperature, precipitation, PM2.5 as a substance) vs the MEASUREMENTS themselves (daily max temperature, annual PM2.5 concentration)?
>
> **A) Single hierarchy** — measurements only. Simpler. 'Temperature' is just a group label.
> **B) Dual hierarchy** — one tree for phenomena, one for measurements, connected by a property. Richer but more complex. Matches the BFO/OBI standard.
> **C) Reference external** — don't build a phenomenon layer. Point to ENVO/CHEBI/PATO for what things ARE. Least work, depends on external ontologies.
>
> For most projects, A or C works. B is for large-scale ontology projects that need formal phenomenon modeling."

### Question 4: Ecosystem

> "Does this ontology need to work with any existing ontology community?
>
> **A) OBO Foundry** — follow their rules: BFO upper ontology, opaque numeric IRIs, reuse ENVO/CHEBI. Required if you want to be listed on obofoundry.org.
> **B) Standalone** — your own namespace, your own conventions. No external dependencies.
> **C) Hybrid** — align with BFO concepts but don't formally comply. Reuse terms via SKOS links.
>
> If you're building for a specific research group, B or C. If you want community adoption, A."

### Question 5: External Alignment

> "When I find a matching concept in BioPortal (e.g., CHEBI has 'sulfate' which matches your PM2.5 sulfate variable), how should I connect them?
>
> **A) Import** — formally bring the external class into your ontology with `owl:equivalentClass`. Your ontology depends on theirs.
> **B) Reference** — add a `skos:exactMatch` or `skos:closeMatch` link. No dependency, just a pointer.
> **C) Self-contained** — no links to external ontologies. Fastest, but no interoperability.
>
> B is usually the sweet spot — you get discoverability without dependency."

### After All 5 Questions

Summarize and confirm:

> "Here's what I recorded:
> 1. Purpose: B (queryable catalog)
> 2. Variable modeling: B (decomposed with restrictions)
> 3. Quality layer: C (reference external via ENVO/CHEBI)
> 4. Ecosystem: C (hybrid, BFO-aligned but not formal OBO)
> 5. External alignment: B (SKOS reference links)
>
> Does this look right? I'll save it to `design-decisions.md` and follow it for everything I build."

Wait for confirmation. Then write the file and proceed to competency questions.

### Competency Questions

After design decisions are locked:

> "Now let's define what the ontology should answer. Give me 5-10 questions that researchers should be able to ask. For example:
> - 'What variables measure air quality at census tract level?'
> - 'Which datasets have daily temperature data?'
> - 'What chemical components make up PM2.5?'
>
> What questions matter for your project?"

Record CQs in the design-decisions.md file.

### design-decisions.md Template

```markdown
# Ontology Design Decisions

Project: [name]
Date: [date]
Domain: [domain description]

## Design Choices

1. **Purpose:** [A/B/C] — [brief description]
2. **Variable modeling:** [A/B/C] — [brief description]
3. **Quality layer:** [A/B/C] — [brief description]
4. **Ecosystem:** [A/B/C] — [brief description]
5. **External alignment:** [A/B/C] — [brief description]

## Conventions

- Namespace: [IRI]
- Class naming: [CamelCase / underscore / opaque]
- Property naming: [camelCase]
- Target external ontologies: [list]

## Competency Questions

1. [CQ1]
2. [CQ2]
3. [CQ3]
...

## Notes

[Any additional context or constraints]
```
