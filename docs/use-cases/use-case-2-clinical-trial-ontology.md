# Use Case 2: Clinical Trial Ontology (Demonstration)

## Objective

Demonstrate that the ontology agent is domain-agnostic by designing a clinical trial ontology from a conversational description — no data dictionary, no file input, just a domain expert describing what they need.

## Input

User prompt:
> "I need an ontology for clinical trial data — phases, endpoints, interventions, adverse events."

## Design Decisions (from SCOPE conversation)

| Choice | Decision | Rationale |
|--------|----------|-----------|
| Purpose | B (queryable catalog) | Need to query trials by phase, endpoint type, intervention |
| Consumer | SPARQL endpoints + human browsing | Application integration |
| Ecosystem | Hybrid (BFO-aligned) | Biomedical domain, interop with OBI/OAE |
| Variable modeling | B (decomposed) | Dimensions queryable (phase, blinding, endpoint type) |
| External alignment | Reference only (SKOS) | OBI and OAE exist but heavy to import |

## CQ-to-Pattern Mapping

The agent consulted `modeling-patterns.md` to map competency questions to OWL constructs:

| CQ | Pattern | OWL Construct |
|----|---------|---------------|
| "What Phase III trials have primary efficacy endpoints?" | Pattern 2 (restrictions) | `hasPhase some PhaseIII`, `hasPrimaryEndpoint some EfficacyEndpoint` |
| "Can a trial be both Phase I and Phase III?" | Pattern 4+5 (disjointness + value partition) | `owl:AllDisjoint` over phase classes |
| "What drug at what dosage to which arm?" | Pattern 7 (N-ary relations) | Reified `InterventionAssignment` class |
| "What severity grades exist for adverse events?" | Pattern 5 (value partition) | Closed set: Grade1-Grade5 + disjoint |
| "What does 'overall survival' measure?" | Pattern 9 (quality/measurement) | `measuresOutcome some Survival` |
| "What parts of a composite endpoint?" | Pattern 6 (part-whole) | `hasPart` transitive property |

## Proposed Hierarchy

```
ClinicalTrialEntity
├── TrialVariable
│   ├── TrialDesignVariable
│   │   ├── TrialPhase (value partition: I, II, III, IV)
│   │   ├── BlindingMethod (value partition: Open, Single, Double)
│   │   └── RandomizationMethod
│   ├── EndpointVariable
│   │   ├── PrimaryEndpoint
│   │   ├── SecondaryEndpoint
│   │   └── ExploratoryEndpoint
│   ├── InterventionVariable
│   │   ├── DrugIntervention
│   │   └── ProcedureIntervention
│   └── AdverseEventVariable
│       ├── SeverityGrade (value partition: 1-5)
│       └── CausalityAssessment
├── OutcomeEntity (external: what endpoints measure)
│   ├── Survival
│   ├── Progression
│   └── Response
└── InterventionAssignment (N-ary: drug × dosage × arm × schedule)
```

## Key Modeling Decisions

1. **Trial phases as value partition** — closed, disjoint, exhaustive. A trial cannot be both Phase I and Phase III.
2. **Intervention-arm-dosage as N-ary relation** — requires reification because binary OWL properties cannot express three-way relationships.
3. **Endpoint vs outcome distinction** — Pattern 9 separates the measurement (endpoint) from what it measures (clinical outcome). `OverallSurvivalEndpoint measuresOutcome some Survival`.
4. **SKOS alignment to OBI** — `skos:closeMatch` to OBI:clinical trial, OAE:adverse event. No owl:imports to avoid dependency.

## What This Demonstrates

1. **Domain-agnostic** — same agent, same skill, different domain (clinical trials vs exposome)
2. **Conversation-based ingest** — no data dictionary needed; concepts extracted from dialogue
3. **CQ-driven modeling** — competency questions determine which OWL patterns to use
4. **Cited knowledge** — every pattern choice traces to W3C/OBO/Stanford references
5. **Multiple patterns in one ontology** — value partitions (phases), restrictions (endpoints), N-ary (interventions), quality/measurement (outcomes) coexist

## How to Run

```
> Build an ontology for clinical trial data — phases, endpoints, interventions, adverse events
```

The agent will enter SCOPE (no design-decisions.md exists), ask 5 questions, elicit CQs, then proceed through the pipeline.
