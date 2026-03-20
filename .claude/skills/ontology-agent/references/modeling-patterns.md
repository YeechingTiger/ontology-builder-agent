# Modeling Patterns Reference

A decision framework mapping competency question types to OWL modeling patterns. Each mapping cites the authoritative source so humans can verify the reasoning.

## How to Use This

During SCOPE, after eliciting competency questions:
1. Classify each CQ by the pattern type it requires (see table below)
2. The most expressive pattern required by any CQ determines the minimum OWL complexity
3. Record the chosen patterns in design-decisions.md

## CQ-to-Pattern Mapping

### Pattern 1: Simple Taxonomy

**When CQs ask:** "What types of X exist?" "What is X a kind of?" "List all concepts in domain Y."

**OWL constructs:** `rdfs:subClassOf`, `rdfs:label`, `skos:definition`

**Example CQ:** "What climate variables are in this dataset?"
→ Answerable with a class hierarchy alone. No properties or restrictions needed.

**Source:** Noy & McGuinness (2001) §4.2–4.4: "Define classes in the ontology... arrange the classes in a taxonomic (subclass–superclass) hierarchy." The guide presents class hierarchy as the foundational first step, sufficient when the goal is enumeration and browsing.
[Ontology Development 101, Stanford KSL-01-05](https://protege.stanford.edu/publications/ontology_development/ontology101.pdf)

---

### Pattern 2: Existential Restrictions (someValuesFrom)

**When CQs ask:** "What X has relationship to Y?" "Find all X that involve Y." "What X measures/affects/produces Y?"

**OWL constructs:** `owl:Restriction`, `owl:someValuesFrom`, `owl:ObjectProperty`

**Example CQ:** "What variables measure air quality?"
→ Requires a property (`measuresQuality`) and a restriction (`measuresQuality some AirQuality`).

**Source:** OBO Academy, Ontology Design lesson: "Existential restrictions... describe classes based on relationships to other classes. Captures 'at least one' participation in a property." Used when modeling "necessary relationships without closure — expressing what instances must participate in."
[OBO Academy: Ontology Design](https://oboacademy.github.io/obook/lesson/ontology-design/)

**Also:** Noy & McGuinness (2001) §5–6: Properties are introduced when "we need to describe internal structure of concepts" — specifically when CQs require querying by relationships, not just hierarchy.
[Ontology Development 101](https://protege.stanford.edu/publications/ontology_development/ontology101.pdf)

---

### Pattern 3: Defined Classes (Equivalence Axioms)

**When CQs ask:** "Is X automatically a Y based on its properties?" "Classify X for me." "What category does X fall into given its characteristics?"

**OWL constructs:** `owl:equivalentClass`, `owl:intersectionOf`, `owl:Restriction`

**Example CQ:** "Should a variable that measures PM2.5 sulfate at daily resolution automatically be classified as a daily air quality measure?"
→ Requires a defined class with necessary AND sufficient conditions, so the reasoner can infer classification.

**Source:** OBO Academy, Ontology Design lesson: "Automatic classification results from defined classes, allowing reasoners to infer parent classes without explicit assertions." Equivalence axioms "provide logical definitions using intersection and restrictions" and are used when "automatic inference is desired."
[OBO Academy: Ontology Design](https://oboacademy.github.io/obook/lesson/ontology-design/)

**Note:** This is the most expressive pattern in common use. Noy & McGuinness (2001) §4.1 caution: "There is no single correct ontology... the best solution almost always depends on the application." Defined classes add modeling complexity that is only justified when reasoning/auto-classification is an explicit requirement.

---

### Pattern 4: Disjointness

**When CQs ask:** "Can X ever be both A and B?" "Are these categories mutually exclusive?" "Detect contradictions in the data."

**OWL constructs:** `owl:AllDisjoint`, `owl:disjointWith`

**Example CQ:** "A variable cannot be both a temperature measure and a precipitation measure."
→ Requires disjointness axiom between sibling classes.

**Source:** OBO Academy, Ontology Design lesson: Disjointness "restricts overlap between classes. Asserts no individual can belong to multiple disjoint classes." Primary use is "quality control by identifying unsatisfiable classes created through contradictory axioms, revealing modeling errors."
[OBO Academy: Ontology Design](https://oboacademy.github.io/obook/lesson/ontology-design/)

---

### Pattern 5: Value Partition

**When CQs ask:** "What are the possible values of X?" "Is Y in the set {A, B, C}?" "Enumerate the valid options for X."

**OWL constructs:** `owl:unionOf`, `owl:AllDisjoint`, `owl:equivalentClass` (covering axiom)

**Example CQ:** "What are the valid spatial resolutions: census tract, county, state?"
→ Requires a value partition: an exhaustive, mutually exclusive set of classes covering a dimension.

**Source:** Rector (2005), W3C Working Group Note: "Representing Specified Values in OWL: 'value partitions' and 'value sets'." Addresses the problem of representing a fixed, closed set of values as OWL classes when the values are not individuals but types. The pattern uses a covering axiom (union = parent) plus pairwise disjointness to enforce closure.
[W3C OEP: Value Partitions](https://www.w3.org/2001/sw/BestPractices/OEP/)

---

### Pattern 6: Part-Whole (Mereology)

**When CQs ask:** "What are the parts of X?" "What is X composed of?" "Is Y contained within Z?"

**OWL constructs:** `owl:ObjectProperty` (partOf/hasPart), `owl:TransitiveProperty`

**Example CQ:** "What chemical components make up PM2.5?"
→ Requires a partOf/hasPart property. Transitivity enables reasoning: if sulfate is part of PM2.5, and PM2.5 is part of atmospheric aerosol, then sulfate is part of atmospheric aerosol.

**Source:** Rector & Welty, W3C Editor's Draft: "Simple part-whole relations in OWL Ontologies." Notes that "OWL does not provide any special primitives for part-whole relations, but contains sufficient expressive power to capture most, but not all, of the common cases." Recommends transitive partOf property with domain/range constraints.
[W3C OEP: Part-Whole Relations](https://www.w3.org/2001/sw/BestPractices/OEP/)

**Also:** OBO Academy, Modeling with Object Properties: Transitivity "enables chaining relationships. The classic example: if part-of is transitive and eye is part of head, and head is part of body, then eye is part of body."
[OBO Academy: Object Properties](https://oboacademy.github.io/obook/lesson/modelling-with-object-properties/)

---

### Pattern 7: N-ary Relations

**When CQs ask:** "What is the relationship between X, Y, AND Z together?" "Who did what, when, and where?" "What was the dosage of drug X for patient Y in trial Z?"

**OWL constructs:** Reification — create a class representing the relation, with properties linking to each participant.

**Example CQ:** "What intervention was given to which patient group at what dosage in this trial?"
→ Binary OWL properties can only connect two things. A three-way relationship (intervention × patient group × dosage) requires reification: create an `InterventionEvent` class with properties `hasIntervention`, `hasPatientGroup`, `hasDosage`.

**Source:** Noy & Rector (2006), W3C Working Group Note: "Defining N-ary Relations on the Semantic Web." Addresses "limitations of binary predicates in RDF/OWL." The pattern introduces a new class to represent the relation itself, connecting participants via binary properties.
[W3C OEP: N-ary Relations](https://www.w3.org/2001/sw/BestPractices/OEP/)

---

### Pattern 8: Object Property Modeling

**When CQs ask:** "If X is related to Y, and Y is related to Z, is X related to Z?" "What properties does this relationship have?"

**OWL constructs:** `owl:TransitiveProperty`, `owl:SymmetricProperty`, `owl:InverseOf`, `owl:propertyChainAxiom`

**Example CQ:** "If Study A is part of Program B, and Program B is funded by Agency C, what agency funds Study A?"
→ Requires a property chain: `fundedBy ∘ partOf → fundedBy`

**Source:** OBO Academy, Modeling with Object Properties: "Object properties are of central importance to all ontological modelling in the OBO sphere." Covers five property characteristics: sub-property relationships, domain constraints, range constraints, transitivity, and property chains. Property chains are "more flexible than simple transitivity, allowing reasoning across multiple properties in sequence."
[OBO Academy: Object Properties](https://oboacademy.github.io/obook/lesson/modelling-with-object-properties/)

---

### Pattern 9: Quality/Measurement Distinction

**When CQs ask:** "What does this variable measure?" "Is this the thing itself or a measurement of the thing?" "Distinguish the phenomenon from the observation."

**OWL constructs:** Two parallel hierarchies connected by `measuresQuality` or similar property.

**Example CQ:** "What environmental quality does PM2.5 sulfate concentration measure?"
→ Requires separating the quality (sulfate as a chemical entity, from CHEBI) from the measurement variable (PM2.5 sulfate concentration, in your ontology). Connected via a property like `measuresQuality some CHEBI:sulfate`.

**Source:** This pattern is implicit in the BFO distinction between **continuants** (things that exist) and **occurrents** (processes), and in PATO's role as a quality ontology separate from the entities that bear those qualities. The OBO ecosystem explicitly separates the quality from the measurement:
- PATO defines qualities (temperature, mass, pressure)
- Domain ontologies define what bears them (organisms, environments)
- Measurement ontologies define how we observe them (variables, instruments)

The distinction is grounded in BFO's top-level categories. Smith et al. (2005): "BFO distinguishes between continuants (entities that persist through time) and occurrents (entities that unfold through time)."
[OBO Foundry Principles](http://obofoundry.org/principles/fp-000-summary.html)

**Note:** This is the pattern most often confused by novices. The current skill's `external-alignment.md` already warns: "Your temperature VARIABLE is not the same as the QUALITY of temperature. One is an information artifact, the other is a physical property."

---

## Decision Flowchart

```
CQ requires...
  │
  ├── just listing/browsing concepts?
  │     → Pattern 1: Simple Taxonomy
  │
  ├── querying by relationships?
  │     → Pattern 2: Existential Restrictions
  │
  ├── automatic classification by reasoner?
  │     → Pattern 3: Defined Classes
  │
  ├── mutual exclusion between categories?
  │     → Pattern 4: Disjointness
  │
  ├── closed set of values?
  │     → Pattern 5: Value Partition
  │
  ├── compositional structure (parts)?
  │     → Pattern 6: Part-Whole
  │
  ├── 3+ participants in a relationship?
  │     → Pattern 7: N-ary Relations
  │
  ├── chained/transitive reasoning?
  │     → Pattern 8: Object Property Modeling
  │
  └── distinguishing phenomena from measurements?
        → Pattern 9: Quality/Measurement Distinction
```

## Pattern Compatibility with Design Choices

| Pattern | Purpose A (vocab) | Purpose B (catalog) | Purpose C (reasoning) |
|---------|:-:|:-:|:-:|
| 1. Simple Taxonomy | ✅ always | ✅ always | ✅ always |
| 2. Existential Restrictions | — | ✅ needed | ✅ needed |
| 3. Defined Classes | — | — | ✅ needed |
| 4. Disjointness | optional | recommended | ✅ needed |
| 5. Value Partition | — | ✅ if closed sets needed | ✅ if closed sets needed |
| 6. Part-Whole | optional | ✅ if composition CQs | ✅ if composition CQs |
| 7. N-ary Relations | — | ✅ if multi-participant CQs | ✅ if multi-participant CQs |
| 8. Object Properties | — | ✅ needed | ✅ needed |
| 9. Quality/Measurement | optional annotation | ✅ if external alignment | ✅ if external alignment |

## References

1. Noy, N.F. & McGuinness, D.L. (2001). "Ontology Development 101: A Guide to Creating Your First Ontology." Stanford Knowledge Systems Laboratory Technical Report KSL-01-05.
   https://protege.stanford.edu/publications/ontology_development/ontology101.pdf

2. Rector, A. (2005). "Representing Specified Values in OWL: 'value partitions' and 'value sets'." W3C Working Group Note.
   https://www.w3.org/2001/sw/BestPractices/OEP/

3. Noy, N.F. & Rector, A. (2006). "Defining N-ary Relations on the Semantic Web." W3C Working Group Note.
   https://www.w3.org/2001/sw/BestPractices/OEP/

4. Rector, A. & Welty, C. "Simple part-whole relations in OWL Ontologies." W3C Editor's Draft.
   https://www.w3.org/2001/sw/BestPractices/OEP/

5. Noy, N.F. (2005). "Representing Classes As Property Values on the Semantic Web." W3C Working Group Note.
   https://www.w3.org/2001/sw/BestPractices/OEP/

6. OBO Academy. "Ontology Design." OBO Semantic Engineering Training.
   https://oboacademy.github.io/obook/lesson/ontology-design/

7. OBO Academy. "Modelling with Object Properties." OBO Semantic Engineering Training.
   https://oboacademy.github.io/obook/lesson/modelling-with-object-properties/

8. OBO Foundry. "OBO Foundry Principles."
   http://obofoundry.org/principles/fp-000-summary.html

9. Gangemi, A. (2005). "Ontology Design Patterns for Semantic Web Content." International Semantic Web Conference.
   https://link.springer.com/chapter/10.1007/11574620_21

10. Egaña Aranguren, M. et al. "Ontology Design Patterns." University of Manchester ODP Catalog.
    http://www.gong.manchester.ac.uk/odp/html/
