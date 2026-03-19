# Cross-Reference

## Purpose
Look up a concept in external ontologies (BioPortal, OLS) and compare it with the current ontology. Suggest semantic mappings.

## When to Use
- User wants to know if a concept exists in external ontologies
- User asks "is there an existing ontology term for X?"
- User wants to align a local class with an external standard
- User asks to add a mapping (exactMatch, closeMatch, equivalentClass) to an existing class

## Input
The user provides:
- **concept name or IRI** (required): The term to look up
- **target ontologies** (optional): Specific ontologies to search (e.g., ENVO, CHEBI, GO). If not specified, search broadly.
- **local class IRI** (optional): A local class to map to the external term

If concept name is missing, ask for it before proceeding.

## Process

### Step 1: Search external ontologies
Call `lookup_bioportal` with the concept name, optionally scoped to requested ontologies.
Call `lookup_ols` as well (results may differ).

For each external result, capture:
- External IRI
- Label
- Definition
- Ontology it belongs to
- Match score / similarity

### Step 2: Compare with local ontology
Call `search_classes` to find any existing local classes with similar labels.
Call `find_similar` to find near-matches.

Build a comparison table:
```
External matches for "[concept name]":

BioPortal results:
  1. [OntologyPrefix:ID] "[label]" ([Ontology Name])
     Definition: [definition]
     Match quality: exact label / similar label / related

OLS results:
  2. [OntologyPrefix:ID] "[label]" ([Ontology Name])
     Definition: [definition]
     Match quality: [quality]

Local ontology matches:
  3. [local:IRI] "[label]"
     Definition: [definition]
```

### Step 3: Recommend a mapping type
Based on definition similarity, suggest the appropriate SKOS/OWL relationship:
- **owl:equivalentClass** — same concept, same meaning (use for formal logical reuse)
- **skos:exactMatch** — same concept in a different vocabulary (use for cross-vocabulary alignment)
- **skos:closeMatch** — similar but not identical
- **skos:broadMatch** / **skos:narrowMatch** — hierarchical relationship
- **rdfs:seeAlso** — informational reference only

Present the recommendation with reasoning:
```
Recommended mapping: skos:exactMatch
Reason: The external definition "[...]" matches the local definition "[...]" with high
        semantic overlap. The concept scope is the same.

Alternative: owl:equivalentClass if you intend to formally import this class.
```

### Step 4 (optional): Apply the mapping
If the user wants to apply the mapping and a local class IRI was provided (or can be identified):
Call `add_annotation` to attach the mapping predicate and external IRI to the local class.

Confirm the annotation was added by calling `get_class`.

## Mapping Type Reference

| Relationship | When to Use |
|---|---|
| `owl:equivalentClass` | Formal logical equivalence; triggers import requirements |
| `skos:exactMatch` | Same concept, cross-vocabulary alignment; no import required |
| `skos:closeMatch` | Similar but not identical; use when definitions differ slightly |
| `skos:broadMatch` | External concept is broader (more general) than local |
| `skos:narrowMatch` | External concept is narrower (more specific) than local |
| `rdfs:seeAlso` | Informational link only; no semantic claim |

## Available MCP Tools
- `lookup_bioportal` — search BioPortal for external ontology terms
- `lookup_ols` — search OLS (Ontology Lookup Service)
- `get_external_class` — retrieve full metadata for a specific external class by IRI
- `search_classes` — find matching local classes
- `find_similar` — fuzzy search in local ontology
- `add_annotation` — apply a mapping predicate to a local class
- `get_class` — verify annotations after update
