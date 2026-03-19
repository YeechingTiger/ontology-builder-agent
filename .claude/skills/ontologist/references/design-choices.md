# Ontology Design Choices

Every ontology project faces the same 5 design decisions. These are NOT technical details — they shape the entire ontology. Present them to the user at the start (Scope phase) and get explicit decisions before building anything.

## How to Use This

During the Scope phase, walk the user through each choice. Explain the trade-offs in plain language. Once they decide, record the decisions in a `design-decisions.md` file in the project. All subsequent phases (capture, model, integrate, evaluate, release) follow these decisions consistently.

---

## Choice 1: What is the ontology FOR?

Ask: "What's the main use case for this ontology?"

| Option | When to choose | What it means for building |
|--------|---------------|--------------------------|
| **A) Controlled vocabulary** | Tagging, browsing, cataloging. "I want an organized list of concepts." | SubClassOf hierarchy with labels and definitions. Properties optional. SpacEO is an example. |
| **B) Queryable data catalog** | Finding variables by properties. "I want to ask: what variables are measured in μg/m³ at 1km resolution?" | Hierarchy + object properties + OWL restrictions on every class. SPARQL-friendly. |
| **C) Reasoning engine** | Inferring new knowledge. "I want the reasoner to classify concepts automatically based on their properties." | Full OWL DL: defined classes (necessary+sufficient conditions), disjointness, complex axioms. More work upfront, more power. |

**Default recommendation:** B (queryable catalog) for most data science projects. A if budget/time is very limited. C only if reasoning is explicitly needed.

**Impact on the rest of the build:**
- A: You can skip restrictions and disjointness. Focus on hierarchy and labels.
- B: Every leaf class needs 3-5 restrictions (unit, resolution, source, quality). Properties must be created and used.
- C: Every class needs necessary and sufficient conditions. Disjointness is critical. Expect longer build time.

---

## Choice 2: Who/what consumes the ontology?

Ask: "Who or what system will use this ontology?"

| Consumer | What matters most |
|----------|-----------------|
| **Humans** (browsing in Protégé, BioPortal) | Clear labels, good definitions, intuitive hierarchy |
| **SPARQL endpoints** | Properties used as restrictions, consistent annotation patterns |
| **Reasoners** (HermiT, ELK) | Axiom completeness, disjointness, no contradictions |
| **Other ontologies** (interop) | External alignment (owl:imports, equivalentClass, SKOS mappings) |
| **Applications/APIs** | Stable IRIs, machine-readable annotations, JSON-LD export |

Multiple consumers are common. Prioritize the primary one.

---

## Choice 3: What ecosystem?

Ask: "Does this ontology need to work with existing ontology communities?"

| Ecosystem | What it requires | When to choose |
|-----------|-----------------|----------------|
| **OBO Foundry** | BFO upper ontology, opaque numeric IRIs, textual definitions on all terms, reuse ENVO/CHEBI/etc., open license | Biomedical/environmental domain AND need to be listed in OBO Foundry or interop with OBO ontologies |
| **Schema.org** | schema.org types, JSON-LD, web-friendly | Web data, SEO, Google Dataset Search |
| **Standalone** | Your own namespace, no dependencies | Internal project, no interop requirements |
| **Hybrid** | BFO-aligned concepts but not full OBO compliance | Want conceptual alignment with BFO but don't need formal OBO membership |

**Default recommendation:** Hybrid for scientific ontologies (align with BFO concepts, reuse ENVO/CHEBI where relevant, but don't require full OBO compliance). Standalone if purely internal.

---

## Choice 4: How to model data variables?

Ask: "The data dictionaries have variables like 'lapophalf' (low access population at half mile). How should we represent these?"

This is the most consequential design choice. Three valid approaches:

### Option A: Variables as classes, dimensions in the name

```
Food_Access_Exposome_Statistic
  General_Distance_Based_Low_Food_Access_Population_Statistic
    Number_of_Low_Access_Population_at_Half_Mile      ← class
    Number_of_Low_Access_Population_at_1_Mile         ← class
    Percentage_of_Low_Access_Population_at_Half_Mile   ← class
```

**Pros:** Simple to build. Easy to browse. No axiom complexity.
**Cons:** Dimensions (distance, demographic, measure type) are encoded in the label, not queryable. Can't ask "find all half-mile measures."
**When:** Choice 1 = A (controlled vocabulary). SpacEO uses this.

### Option B: Variables as classes with restriction axioms

```
FoodAccessVariable
  LowAccessPopulationHalfMile
    hasAccessDistance some HalfMile           ← restriction
    hasDemographicGroup some AllPopulation    ← restriction
    hasMeasureType some Count                ← restriction
```

**Pros:** Dimensions are queryable via SPARQL. Reasoner can check consistency. Building blocks (HalfMile, AllPopulation) are reusable.
**Cons:** More work to build. Need to define properties and filler classes.
**When:** Choice 1 = B or C. Need to answer questions about dimensions.

### Option C: Variables as instances of a pattern

```
FoodAccessMeasurement (class)
  lapophalf (INSTANCE of FoodAccessMeasurement)
    hasAccessDistance = HalfMile
    hasDemographicGroup = AllPopulation
    hasMeasureType = Count
```

**Pros:** Most flexible. Instances can have data property values. Closest to a database row.
**Cons:** Classes and instances mix. Some tools handle this differently. SPARQL queries change shape.
**When:** Variables are truly individual data points, not concept types.

**Default recommendation:** B for data catalog projects. A if simplicity is paramount. C for database-like use cases.

---

## Choice 5: External alignment strategy

Ask: "Should we link to external ontologies like ENVO, CHEBI?"

| Strategy | What it means |
|----------|--------------|
| **Maximum reuse** | Import external classes via owl:imports. Use owl:equivalentClass. Your ontology depends on external ontologies. |
| **Reference only** | No imports. Use skos:exactMatch/closeMatch/seeAlso to point at external IRIs. No dependency. |
| **Self-contained** | No external references at all. Fastest to build. No interop. |

**Default recommendation:** Reference only (SKOS mappings) for most projects. Maximum reuse only if you're building within the OBO ecosystem.

---

## Recording Decisions

After walking through all 5 choices, create a `design-decisions.md` in the project:

```markdown
# Ontology Design Decisions

Date: [date]
Project: [name]

1. Purpose: B (queryable data catalog)
2. Primary consumer: SPARQL endpoints + human browsing
3. Ecosystem: Hybrid (BFO-aligned, reuse ENVO/CHEBI via SKOS mappings)
4. Variable modeling: B (classes with restriction axioms)
5. External alignment: Reference only (skos:exactMatch, no owl:imports)

These decisions guide all subsequent ontology work.
```

Then in every subsequent phase, refer back to this document when making modeling choices.

---

## After Design Choices: Competency Questions

Ask: "What questions should this ontology answer? Give me 5-10."

Good CQs are specific and testable with SPARQL:
- "What variables measure air quality at census-tract level?"
- "Which datasets have daily temperature data?"
- "What chemical components make up PM2.5?"

Bad CQs are vague:
- "What is the exposome?" (not answerable by an ontology)

Record CQs in the design-decisions.md. Every class and property you create should trace back to a CQ. Test each CQ with `sparql_query` during evaluation.
