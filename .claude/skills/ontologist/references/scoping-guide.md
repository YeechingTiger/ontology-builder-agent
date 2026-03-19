# Scoping Guide

## Competency Questions

Competency questions (CQs) are natural-language questions the ontology must be able to answer. They drive every design decision — if you can't trace a class or property back to a CQ, question whether it belongs.

### How to Write Good CQs

Ask the user: "What questions do you need this ontology to answer?" Then help them formalize:

**Good CQs are specific and testable:**
- CQ1: "What variables measure air quality at census-tract level?"
- CQ2: "Which datasets have daily temperature data?"
- CQ3: "Are PRISM Tmax and EPA AQS daily_max_temp measuring the same thing?"
- CQ4: "What chemical components make up PM2.5 in the ACAG dataset?"
- CQ5: "What is the spatial resolution of all precipitation measurements?"

**Bad CQs are vague:**
- "What is the exposome?" (too philosophical)
- "Tell me about climate" (not a question the ontology answers)

### From CQs to Design Requirements

Each CQ implies needed structures:
- CQ1 needs: AirQuality subclasses + hasSpatialResolution property + CensusTract value
- CQ2 needs: dcterms:source annotation + hasTemporalResolution property + Daily value
- CQ3 needs: skos:exactMatch between equivalent variables from different sources
- CQ4 needs: a PM2.5 parent class with chemical component subclasses
- CQ5 needs: hasSpatialResolution as a queryable property (not just a string annotation)

### Testing CQs with SPARQL

Every CQ should be translatable to a SPARQL query. After building the ontology, test each one:

```sparql
# CQ1: What variables measure air quality at census-tract level?
SELECT ?var ?label WHERE {
  ?var rdfs:subClassOf* spaceo:AirQualityVariable .
  ?var rdfs:label ?label .
  # Requires hasSpatialResolution as an OWL restriction to be queryable
}
```

If a CQ query returns empty, the ontology is missing something. Diagnose what's needed and fix it.

## Upper Ontology Selection

For biomedical/environmental ontologies, recommend **BFO** (Basic Formal Ontology) — it's the standard used by the OBO Foundry (ExO, ENVO, CHEBI all use it).

For lightweight data catalogs, **no upper ontology** is fine — just well-organized SubClassOf hierarchy with standard annotations.

For web data, consider **schema.org** alignment.

Ask the user which interoperability they need before deciding.

## Naming Conventions

Establish at the start and document:
- **Classes:** CamelCase (e.g., `ParticulateMatterVariable`)
- **Properties:** camelCase (e.g., `hasSpatialResolution`)
- **Individuals:** CamelCase or ALLCAPS for enums (e.g., `CensusTract`, `Grid800m`)
- **Labels:** Human-readable, may differ from IRI local name
- **Definitions:** Genus-differentia style: "An X that Y"
