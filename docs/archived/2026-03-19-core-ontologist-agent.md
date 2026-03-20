# Core Ontologist Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade the MCP server with 7 new OWL tools (restrictions, disjointness, imports, value partitions, design patterns, reasoner, SPARQL), restructure 13 skills into 6 workflow phases, and separate the exposome layer.

**Architecture:** 4 new engine modules (axiom.py, reasoner.py, sparql.py, pattern.py) following the existing engine pattern. 7 new MCP tools wired into server.py. 6 workflow skills replacing 13 tool-level skills. Exposome skills moved to subdirectory.

**Tech Stack:** Python 3.12, owlready2, rdflib, FastMCP, pytest

**Spec:** `docs/specs/2026-03-19-core-ontologist-agent.md`

---

## File Structure

All paths relative to repository root (`ontology-builder-agent/`).

### New Files

```
ontology-builder-mcp/
  engine/
    axiom.py                          # Task 1 — restriction, disjoint, import axioms
    reasoner.py                       # Task 2 — HermiT reasoner wrapper
    sparql.py                         # Task 3 — SPARQL query via rdflib
    pattern.py                        # Task 4 — design pattern engine
  patterns/
    measurement.yaml                  # Task 4 — measurement pattern template
    value-partition.yaml              # Task 4 — value partition pattern template
    spatial-temporal.yaml             # Task 4 — spatial-temporal pattern template
    provenance.yaml                   # Task 4 — provenance pattern template
  tests/
    test_axiom.py                     # Task 1 — axiom engine tests
    test_reasoner.py                  # Task 2 — reasoner engine tests
    test_sparql.py                    # Task 3 — SPARQL engine tests
    test_pattern.py                   # Task 4 — pattern engine tests
    test_core_workflow.py             # Task 8 — end-to-end integration test

.claude/skills/
  scope.md                            # Task 6 — workflow phase 1
  capture.md                          # Task 6 — workflow phase 2
  model.md                            # Task 6 — workflow phase 3
  integrate.md                        # Task 6 — workflow phase 4
  evaluate.md                         # Task 6 — workflow phase 5
  release.md                          # Task 6 — workflow phase 6
  exposome/
    domain.yaml                       # Task 7 — exposome domain config
    ingest-dictionary.md              # Task 7 — parse data dictionaries
    normalize-variables.md            # Task 7 — standardize units/types
    build-hierarchy.md                # Task 7 — batch hierarchy builder
    orchestrator.md                   # Task 7 — full pipeline coordinator
```

### Modified Files

```
ontology-builder-mcp/
  server.py                           # Task 5 — wire 7 new tools
  tests/test_server.py                # Task 5 — verify new tool registration
  models/schemas.py                   # Task 5 — add REASONER_ERROR code
```

### Deleted Files (Task 6)

```
.claude/skills/add-concept.md
.claude/skills/search-ontology.md
.claude/skills/cross-reference.md
.claude/skills/export-ontology.md
.claude/skills/validate-ontology.md
.claude/skills/ingest-dictionary.md
.claude/skills/normalize-variables.md
.claude/skills/build-hierarchy.md
.claude/skills/ontology-orchestrator.md
.claude/skills/define-scope.md
.claude/skills/add-relationship.md
.claude/skills/run-reasoner.md
.claude/skills/review-hierarchy.md
```

---

## Task 1: Axiom Engine

### Overview
Create `engine/axiom.py` with an `AxiomEngine` class that adds OWL restrictions, disjointness axioms, and import declarations. Follows the same constructor pattern as `OntologyStore(onto)` and `QueryEngine(onto, store)`.

### Steps

- [ ] **1.1** Write test file `tests/test_axiom.py`
- [ ] **1.2** Create `engine/axiom.py` with `AxiomEngine`
- [ ] **1.3** Run tests and verify all pass
- [ ] **1.4** Commit

### 1.1 — Write test file

Create `ontology-builder-mcp/tests/test_axiom.py`:

```python
# ontology-builder-mcp/tests/test_axiom.py
import pytest
from owlready2 import Thing, AllDisjoint
from engine.store import OntologyStore
from engine.axiom import AxiomEngine


@pytest.fixture
def store(temp_onto):
    return OntologyStore(temp_onto)


@pytest.fixture
def axiom(temp_onto, store):
    return AxiomEngine(temp_onto, store)


def _create_hierarchy(store):
    """Helper: create a small class hierarchy with an object property."""
    parent_iri = store.create_class(label="Exposure", definition="Any exposure variable")
    child_iri = store.create_class(label="ChemicalExposure", definition="Chemical exposure", parent_iri=parent_iri)
    filler_iri = store.create_class(label="Chemical", definition="A chemical substance")
    prop_iri = store.create_property(label="hasAgent", domain_iri=parent_iri, range_type="object", property_type="object")
    return parent_iri, child_iri, filler_iri, prop_iri


# --- Restriction tests ---

def test_add_some_restriction(store, axiom):
    parent_iri, child_iri, filler_iri, prop_iri = _create_hierarchy(store)

    result = axiom.add_restriction(
        class_iri=child_iri,
        property_label="hasAgent",
        restriction_type="some",
        filler_iri_or_value=filler_iri,
    )
    assert result is True

    # Verify the restriction was added to the class's is_a list
    onto = store.onto
    cls = onto["ChemicalExposure"]
    restrictions = [a for a in cls.is_a if not isinstance(a, type)]
    assert len(restrictions) >= 1


def test_add_all_restriction(store, axiom):
    parent_iri, child_iri, filler_iri, prop_iri = _create_hierarchy(store)

    result = axiom.add_restriction(
        class_iri=child_iri,
        property_label="hasAgent",
        restriction_type="all",
        filler_iri_or_value=filler_iri,
    )
    assert result is True

    onto = store.onto
    cls = onto["ChemicalExposure"]
    restrictions = [a for a in cls.is_a if not isinstance(a, type)]
    assert len(restrictions) >= 1


def test_add_cardinality_restriction_exact(store, axiom):
    parent_iri, child_iri, filler_iri, prop_iri = _create_hierarchy(store)

    result = axiom.add_restriction(
        class_iri=child_iri,
        property_label="hasAgent",
        restriction_type="exact",
        filler_iri_or_value=filler_iri,
        cardinality=1,
    )
    assert result is True

    onto = store.onto
    cls = onto["ChemicalExposure"]
    restrictions = [a for a in cls.is_a if not isinstance(a, type)]
    assert len(restrictions) >= 1


def test_add_cardinality_restriction_min(store, axiom):
    parent_iri, child_iri, filler_iri, prop_iri = _create_hierarchy(store)

    result = axiom.add_restriction(
        class_iri=child_iri,
        property_label="hasAgent",
        restriction_type="min",
        filler_iri_or_value=filler_iri,
        cardinality=1,
    )
    assert result is True


def test_add_cardinality_restriction_max(store, axiom):
    parent_iri, child_iri, filler_iri, prop_iri = _create_hierarchy(store)

    result = axiom.add_restriction(
        class_iri=child_iri,
        property_label="hasAgent",
        restriction_type="max",
        filler_iri_or_value=filler_iri,
        cardinality=3,
    )
    assert result is True


# --- Disjoint tests ---

def test_add_disjoint_siblings(store, axiom):
    parent_iri = store.create_class(label="Exposure", definition="Any exposure")
    a_iri = store.create_class(label="AirExposure", definition="Air", parent_iri=parent_iri)
    b_iri = store.create_class(label="WaterExposure", definition="Water", parent_iri=parent_iri)
    c_iri = store.create_class(label="SoilExposure", definition="Soil", parent_iri=parent_iri)

    result = axiom.add_disjoint([a_iri, b_iri, c_iri])
    assert result is True

    # Verify AllDisjoint exists in the ontology
    onto = store.onto
    disjoints = list(onto.disjoint_classes())
    assert len(disjoints) >= 1


# --- Import tests ---

def test_add_import(store, axiom):
    result = axiom.add_import("http://purl.obolibrary.org/obo/envo.owl")
    assert result is True
    assert any(
        str(imp.base_iri).startswith("http://purl.obolibrary.org/obo/envo")
        for imp in store.onto.imported_ontologies
    )


# --- Error handling ---

def test_restriction_nonexistent_class_returns_false(store, axiom):
    result = axiom.add_restriction(
        class_iri="http://spacescans.org/ontology/spaceo#NonExistent",
        property_label="hasAgent",
        restriction_type="some",
        filler_iri_or_value="http://spacescans.org/ontology/spaceo#Anything",
    )
    assert result is False


def test_restriction_nonexistent_property_returns_false(store, axiom):
    iri = store.create_class(label="TestClass", definition="Test")
    filler_iri = store.create_class(label="Filler", definition="Filler")
    result = axiom.add_restriction(
        class_iri=iri,
        property_label="nonExistentProperty",
        restriction_type="some",
        filler_iri_or_value=filler_iri,
    )
    assert result is False


def test_disjoint_nonexistent_class_returns_false(store, axiom):
    real_iri = store.create_class(label="Real", definition="Real class")
    result = axiom.add_disjoint([real_iri, "http://spacescans.org/ontology/spaceo#Fake"])
    assert result is False
```

### 1.2 — Create engine/axiom.py

Create `ontology-builder-mcp/engine/axiom.py`:

```python
# ontology-builder-mcp/engine/axiom.py
from __future__ import annotations
from owlready2 import Thing, AllDisjoint


class AxiomEngine:
    """Adds OWL restriction axioms, disjointness declarations, and imports."""

    def __init__(self, onto, store):
        self.onto = onto
        self.store = store

    def add_restriction(
        self,
        class_iri: str,
        property_label: str,
        restriction_type: str,
        filler_iri_or_value: str,
        cardinality: int | None = None,
    ) -> bool:
        """Add an OWL restriction to a class.

        restriction_type: "some", "all", "exact", "min", "max"
        For "some"/"all", filler_iri_or_value is the filler class IRI.
        For "exact"/"min"/"max", cardinality is required, filler_iri_or_value is the filler class IRI.

        Returns True on success, False if class/property/filler not found.
        """
        cls = self.onto[self.store._local_name(class_iri)]
        if cls is None:
            return False

        prop = self.onto[property_label]
        if prop is None:
            return False

        # Resolve filler class
        filler = self.onto[self.store._local_name(filler_iri_or_value)]
        if filler is None:
            return False

        with self.onto:
            if restriction_type == "some":
                cls.is_a.append(prop.some(filler))
            elif restriction_type == "all":
                cls.is_a.append(prop.only(filler))
            elif restriction_type == "exact":
                if cardinality is None:
                    return False
                cls.is_a.append(prop.exactly(cardinality, filler))
            elif restriction_type == "min":
                if cardinality is None:
                    return False
                cls.is_a.append(prop.min(cardinality, filler))
            elif restriction_type == "max":
                if cardinality is None:
                    return False
                cls.is_a.append(prop.max(cardinality, filler))
            else:
                return False

        return True

    def add_disjoint(self, class_iris: list[str]) -> bool:
        """Declare a set of classes as mutually disjoint using AllDisjoint.

        Returns True on success, False if any class IRI is not found.
        """
        classes = []
        for iri in class_iris:
            cls = self.onto[self.store._local_name(iri)]
            if cls is None:
                return False
            classes.append(cls)

        with self.onto:
            AllDisjoint(classes)

        return True

    def add_import(self, ontology_iri: str) -> bool:
        """Add an owl:imports declaration to the ontology header.

        Returns True on success.
        """
        world = self.onto.world
        imported = world.get_ontology(ontology_iri)
        self.onto.imported_ontologies.append(imported)
        return True
```

### 1.3 — Run tests

```bash
cd ontology-builder-mcp && python -m pytest tests/test_axiom.py -v
```

Expected: all 9 tests pass (test_add_some_restriction, test_add_all_restriction, test_add_cardinality_restriction_exact, test_add_cardinality_restriction_min, test_add_cardinality_restriction_max, test_add_disjoint_siblings, test_add_import, test_restriction_nonexistent_class_returns_false, test_restriction_nonexistent_property_returns_false, test_disjoint_nonexistent_class_returns_false).

### 1.4 — Commit

```bash
cd ontology-builder-mcp && git add engine/axiom.py tests/test_axiom.py && git commit -m "feat: add AxiomEngine with restrictions, disjointness, and imports

TDD — tests written first, then implementation. Covers:
- some/all/exact/min/max OWL restrictions
- AllDisjoint declarations
- owl:imports
- Error handling for nonexistent classes/properties"
```

---

## Task 2: Reasoner Engine

### Overview
Create `engine/reasoner.py` with a `ReasonerEngine` class that wraps owlready2's HermiT reasoner. Gracefully handles missing Java.

### Steps

- [ ] **2.1** Write test file `tests/test_reasoner.py`
- [ ] **2.2** Create `engine/reasoner.py` with `ReasonerEngine`
- [ ] **2.3** Run tests and verify all pass
- [ ] **2.4** Commit

### 2.1 — Write test file

Create `ontology-builder-mcp/tests/test_reasoner.py`:

```python
# ontology-builder-mcp/tests/test_reasoner.py
import shutil
from unittest.mock import patch
import pytest
from engine.store import OntologyStore
from engine.reasoner import ReasonerEngine


@pytest.fixture
def store(temp_onto):
    return OntologyStore(temp_onto)


@pytest.fixture
def reasoner(temp_onto):
    return ReasonerEngine(temp_onto)


@pytest.mark.skipif(not shutil.which("java"), reason="Java required for HermiT")
def test_consistent_ontology(store, reasoner):
    """A simple hierarchy should be consistent."""
    store.create_class(label="Exposure", definition="Any exposure")
    store.create_class(label="AirExposure", definition="Air exposure",
                       parent_iri=store.onto["Exposure"].iri)

    result = reasoner.run(infer_property_values=True)
    assert result["consistent"] is True
    assert isinstance(result["unsatisfiable_classes"], list)
    assert isinstance(result["inferred_subsumptions"], list)


@pytest.mark.skipif(not shutil.which("java"), reason="Java required for HermiT")
def test_reasoner_returns_unsatisfiable_on_contradiction(store, reasoner):
    """An ontology with contradictory axioms should report unsatisfiable classes."""
    from engine.axiom import AxiomEngine
    from owlready2 import Nothing

    axiom = AxiomEngine(store.onto, store)

    a_iri = store.create_class(label="ClassA", definition="A")
    b_iri = store.create_class(label="ClassB", definition="B")

    # Make ClassA disjoint with ClassB
    axiom.add_disjoint([a_iri, b_iri])

    # Now create a class that is subclass of BOTH A and B — contradiction
    with store.onto:
        cls_a = store.onto["ClassA"]
        cls_b = store.onto["ClassB"]
        contradictory = type("Impossible", (cls_a, cls_b), {"namespace": store.onto})

    result = reasoner.run(infer_property_values=False)
    # Either inconsistent or has unsatisfiable classes
    assert result["consistent"] is False or len(result["unsatisfiable_classes"]) > 0


def test_reasoner_without_java_graceful(temp_onto):
    """When Java is not available, the reasoner should return a graceful error."""
    engine = ReasonerEngine(temp_onto)

    with patch("engine.reasoner.shutil.which", return_value=None):
        result = engine.run()

    assert result["consistent"] is None
    assert "error" in result
    assert "Java" in result["error"] or "java" in result["error"]
```

### 2.2 — Create engine/reasoner.py

Create `ontology-builder-mcp/engine/reasoner.py`:

```python
# ontology-builder-mcp/engine/reasoner.py
from __future__ import annotations
import shutil
from owlready2 import Thing, Nothing


class ReasonerEngine:
    """Wraps owlready2's HermiT DL reasoner."""

    def __init__(self, onto):
        self.onto = onto

    def run(self, infer_property_values: bool = True) -> dict:
        """Run the HermiT reasoner on the ontology.

        Returns:
            {
                "consistent": bool | None,
                "unsatisfiable_classes": list[str],
                "inferred_subsumptions": list[dict],
                "error": str (only if Java is missing)
            }
        """
        if shutil.which("java") is None:
            return {
                "consistent": None,
                "unsatisfiable_classes": [],
                "inferred_subsumptions": [],
                "error": "Java not installed — HermiT reasoner requires a Java runtime",
            }

        # Snapshot pre-reasoning parent lists so we can detect new inferred subsumptions
        pre_parents = {}
        for cls in self.onto.classes():
            pre_parents[cls.iri] = set(
                p.iri for p in cls.is_a if hasattr(p, "iri") and p is not Thing
            )

        try:
            from owlready2 import sync_reasoner_hermit
            with self.onto:
                sync_reasoner_hermit(
                    self.onto.world,
                    infer_property_values=infer_property_values,
                )
        except Exception as e:
            error_msg = str(e)
            if "Inconsistent" in error_msg or "inconsistent" in error_msg:
                # Collect unsatisfiable classes (those now equivalent to Nothing)
                unsatisfiable = []
                for cls in self.onto.classes():
                    if Nothing in cls.equivalent_to or cls is Nothing:
                        unsatisfiable.append(cls.iri)
                return {
                    "consistent": False,
                    "unsatisfiable_classes": unsatisfiable,
                    "inferred_subsumptions": [],
                }
            # Re-raise unexpected errors
            return {
                "consistent": None,
                "unsatisfiable_classes": [],
                "inferred_subsumptions": [],
                "error": f"Reasoner error: {error_msg}",
            }

        # Detect unsatisfiable classes
        unsatisfiable = []
        for cls in self.onto.classes():
            if Nothing in cls.equivalent_to:
                unsatisfiable.append(cls.iri)

        # Detect newly inferred subsumptions
        inferred = []
        for cls in self.onto.classes():
            current_parents = set(
                p.iri for p in cls.is_a if hasattr(p, "iri") and p is not Thing
            )
            old_parents = pre_parents.get(cls.iri, set())
            new_parents = current_parents - old_parents
            for parent_iri in new_parents:
                inferred.append({
                    "child": cls.iri,
                    "parent": parent_iri,
                })

        consistent = len(unsatisfiable) == 0
        return {
            "consistent": consistent,
            "unsatisfiable_classes": unsatisfiable,
            "inferred_subsumptions": inferred,
        }
```

### 2.3 — Run tests

```bash
cd ontology-builder-mcp && python -m pytest tests/test_reasoner.py -v
```

Expected: `test_reasoner_without_java_graceful` always passes. `test_consistent_ontology` and `test_reasoner_returns_unsatisfiable_on_contradiction` pass if Java is installed, skipped otherwise.

### 2.4 — Commit

```bash
cd ontology-builder-mcp && git add engine/reasoner.py tests/test_reasoner.py && git commit -m "feat: add ReasonerEngine wrapping HermiT with graceful Java fallback

TDD — tests first. Covers:
- Consistent ontology detection
- Unsatisfiable class reporting
- Graceful error when Java is missing (mocked)"
```

---

## Task 3: SPARQL Engine

### Overview
Create `engine/sparql.py` with a `SparqlEngine` class that serializes the owlready2 ontology to a temporary RDF/XML file, loads it into an rdflib Graph, and executes SPARQL queries.

### Steps

- [ ] **3.1** Write test file `tests/test_sparql.py`
- [ ] **3.2** Create `engine/sparql.py` with `SparqlEngine`
- [ ] **3.3** Run tests and verify all pass
- [ ] **3.4** Commit

### 3.1 — Write test file

Create `ontology-builder-mcp/tests/test_sparql.py`:

```python
# ontology-builder-mcp/tests/test_sparql.py
import pytest
from engine.store import OntologyStore
from engine.sparql import SparqlEngine


@pytest.fixture
def store(temp_onto):
    return OntologyStore(temp_onto)


@pytest.fixture
def sparql(temp_onto):
    return SparqlEngine(temp_onto)


def _populate(store):
    """Create a small hierarchy for querying."""
    parent_iri = store.create_class(label="Exposure", definition="Any exposure variable")
    store.create_class(label="AirExposure", definition="Air exposure", parent_iri=parent_iri)
    store.create_class(label="WaterExposure", definition="Water exposure", parent_iri=parent_iri)
    return parent_iri


def test_select_all_classes(store, sparql):
    _populate(store)

    results = sparql.query("""
        SELECT ?cls ?label WHERE {
            ?cls a owl:Class .
            ?cls rdfs:label ?label .
        }
    """)
    assert isinstance(results, list)
    labels = [r["label"] for r in results]
    assert "Exposure" in labels
    assert "AirExposure" in labels
    assert "WaterExposure" in labels


def test_select_by_parent(store, sparql):
    parent_iri = _populate(store)

    results = sparql.query(f"""
        SELECT ?child ?label WHERE {{
            ?child rdfs:subClassOf <{parent_iri}> .
            ?child rdfs:label ?label .
        }}
    """)
    assert isinstance(results, list)
    labels = [r["label"] for r in results]
    assert "AirExposure" in labels
    assert "WaterExposure" in labels
    assert "Exposure" not in labels


def test_ask_true(store, sparql):
    _populate(store)

    result = sparql.query("""
        ASK { ?cls rdfs:label "AirExposure" }
    """)
    assert result is True


def test_ask_false(store, sparql):
    _populate(store)

    result = sparql.query("""
        ASK { ?cls rdfs:label "NonExistentClass" }
    """)
    assert result is False


def test_prefixed_query(store, sparql):
    """Verify that spaceo: and skos: prefixes are pre-bound."""
    store.create_class(label="PM25", definition="Fine particulate matter", source="ACAG")

    results = sparql.query("""
        SELECT ?cls ?def WHERE {
            ?cls a owl:Class .
            ?cls spaceo:skos_definition ?def .
        }
    """)
    assert isinstance(results, list)
    # At least our PM25 class should appear with its definition
    defs = [r["def"] for r in results]
    assert any("particulate" in d.lower() for d in defs)


def test_empty_results(store, sparql):
    """Query on empty ontology returns empty list."""
    results = sparql.query("""
        SELECT ?cls WHERE { ?cls a owl:Class . ?cls rdfs:label "Nothing" . }
    """)
    assert results == []
```

### 3.2 — Create engine/sparql.py

Create `ontology-builder-mcp/engine/sparql.py`:

```python
# ontology-builder-mcp/engine/sparql.py
from __future__ import annotations
import os
import tempfile
from rdflib import Graph, Namespace


# Standard namespace bindings
SPACEO = Namespace("http://spacescans.org/ontology/spaceo#")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
DCTERMS = Namespace("http://purl.org/dc/terms/")
OWL = Namespace("http://www.w3.org/2002/07/owl#")
RDFS = Namespace("http://www.w3.org/2000/01/rdf-schema#")
RDF = Namespace("http://www.w3.org/1999/02/22-rdf-syntax-ns#")


class SparqlEngine:
    """Execute SPARQL queries against an owlready2 ontology via rdflib."""

    def __init__(self, onto):
        self.onto = onto

    def _to_rdflib_graph(self) -> Graph:
        """Serialize the owlready2 ontology to a temp file and load into rdflib."""
        fd, tmp_path = tempfile.mkstemp(suffix=".rdf")
        os.close(fd)
        try:
            self.onto.save(file=tmp_path, format="rdfxml")
            g = Graph()
            g.parse(tmp_path, format="xml")
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

        # Bind standard prefixes
        g.bind("spaceo", SPACEO)
        g.bind("skos", SKOS)
        g.bind("dcterms", DCTERMS)
        g.bind("owl", OWL)
        g.bind("rdfs", RDFS)
        g.bind("rdf", RDF)

        return g

    def query(self, sparql_string: str, format: str = "json") -> list[dict] | bool:
        """Execute a SPARQL query.

        For SELECT queries: returns a list of dicts (one per row, keys are variable names).
        For ASK queries: returns a bool.

        Args:
            sparql_string: The SPARQL query string. Standard prefixes (owl, rdfs, rdf,
                           skos, dcterms, spaceo) are pre-bound and can be used without
                           explicit PREFIX declarations.
            format: Output format hint (currently only "json" is supported).

        Returns:
            list[dict] for SELECT queries, bool for ASK queries.
        """
        g = self._to_rdflib_graph()

        # Inject prefix declarations if not already present, so users can use
        # short prefixes without explicit PREFIX lines
        prefix_block = ""
        prefix_map = {
            "spaceo": str(SPACEO),
            "skos": str(SKOS),
            "dcterms": str(DCTERMS),
            "owl": str(OWL),
            "rdfs": str(RDFS),
            "rdf": str(RDF),
        }
        for prefix, uri in prefix_map.items():
            # Only add if the query doesn't already declare this prefix
            if f"PREFIX {prefix}:" not in sparql_string.upper().replace("prefix", "PREFIX"):
                prefix_block += f"PREFIX {prefix}: <{uri}>\n"

        full_query = prefix_block + sparql_string

        result = g.query(full_query)

        # ASK query
        if result.type == "ASK":
            return bool(result.askAnswer)

        # SELECT query
        rows = []
        for row in result:
            binding = {}
            for var in result.vars:
                val = row[var]
                if val is not None:
                    binding[str(var)] = str(val)
            rows.append(binding)
        return rows
```

### 3.3 — Run tests

```bash
cd ontology-builder-mcp && python -m pytest tests/test_sparql.py -v
```

Expected: all 6 tests pass.

### 3.4 — Commit

```bash
cd ontology-builder-mcp && git add engine/sparql.py tests/test_sparql.py && git commit -m "feat: add SparqlEngine for SPARQL SELECT/ASK via rdflib

TDD — tests first. Serializes owlready2 ontology to temp RDF/XML,
loads into rdflib Graph with pre-bound prefixes (spaceo, skos, dcterms,
owl, rdfs, rdf), and executes SPARQL queries."
```

---

## Task 4: Pattern Engine + YAML Files

### Overview
Create `engine/pattern.py` with a `PatternEngine` class and 4 YAML pattern templates in a `patterns/` directory. The pattern engine reads YAML templates, substitutes variables, and creates OWL entities using the `OntologyStore` and `AxiomEngine`.

### Steps

- [ ] **4.1** Write test file `tests/test_pattern.py`
- [ ] **4.2** Create `patterns/` directory with 4 YAML files
- [ ] **4.3** Create `engine/pattern.py` with `PatternEngine`
- [ ] **4.4** Run tests and verify all pass
- [ ] **4.5** Commit

### 4.1 — Write test file

Create `ontology-builder-mcp/tests/test_pattern.py`:

```python
# ontology-builder-mcp/tests/test_pattern.py
import pytest
from engine.store import OntologyStore
from engine.axiom import AxiomEngine
from engine.pattern import PatternEngine


@pytest.fixture
def store(temp_onto):
    return OntologyStore(temp_onto)


@pytest.fixture
def axiom(temp_onto, store):
    return AxiomEngine(temp_onto, store)


@pytest.fixture
def pattern(temp_onto, store, axiom):
    return PatternEngine(temp_onto, store, axiom)


def test_list_patterns(pattern):
    names = pattern.list_patterns()
    assert isinstance(names, list)
    assert "measurement" in names
    assert "value-partition" in names
    assert "spatial-temporal" in names
    assert "provenance" in names


def test_get_pattern(pattern):
    p = pattern.get_pattern("measurement")
    assert p is not None
    assert "name" in p
    assert "params" in p
    assert "creates" in p


def test_pattern_not_found(pattern):
    result = pattern.get_pattern("nonexistent")
    assert result is None


def test_apply_measurement_pattern(store, pattern):
    # Create prerequisite classes and properties
    parent_iri = store.create_class(label="Variable", definition="A measured variable")
    quality_iri = store.create_class(label="AirQuality", definition="Quality of air")
    unit_iri = store.create_class(label="MicrogramsPerCubicMeter", definition="ug/m3 unit")
    store.create_property(label="measuresQuality", domain_iri=parent_iri, range_type="object", property_type="object")
    store.create_property(label="hasUnit", domain_iri=parent_iri, range_type="object", property_type="object")

    created_iris = pattern.apply_pattern("measurement", {
        "variable": "PM25",
        "quality": quality_iri,
        "unit": unit_iri,
        "parent": parent_iri,
    })

    assert isinstance(created_iris, list)
    assert len(created_iris) >= 1
    # The variable class should exist
    assert store.onto["PM25"] is not None


def test_apply_provenance_pattern(store, pattern):
    parent_iri = store.create_class(label="Variable", definition="A measured variable")
    dataset_iri = store.create_class(label="ACAG_V5", definition="ACAG dataset v5")
    store.create_property(label="derivedFrom", domain_iri=parent_iri, range_type="object", property_type="object")

    created_iris = pattern.apply_pattern("provenance", {
        "variable": "SulfatePM25",
        "parent": parent_iri,
        "dataset": dataset_iri,
    })

    assert isinstance(created_iris, list)
    assert store.onto["SulfatePM25"] is not None


def test_create_value_partition(store, pattern):
    result = pattern.create_value_partition(
        class_label="SpatialResolution",
        values=["Point", "Grid1km", "Grid4km", "County", "State"],
        parent_iri=None,
    )

    assert "class_iri" in result
    assert "individual_iris" in result
    assert len(result["individual_iris"]) == 5

    # The class should exist
    cls = store.onto["SpatialResolution"]
    assert cls is not None

    # Individuals should exist
    for ind_iri in result["individual_iris"]:
        local = store._local_name(ind_iri)
        assert store.onto[local] is not None


def test_create_value_partition_with_parent(store, pattern):
    parent_iri = store.create_class(label="Resolution", definition="A resolution type")

    result = pattern.create_value_partition(
        class_label="TemporalResolution",
        values=["Daily", "Monthly", "Annual"],
        parent_iri=parent_iri,
    )

    assert "class_iri" in result
    cls = store.onto["TemporalResolution"]
    assert cls is not None
    # Check parent was set
    parents = [p for p in cls.is_a if hasattr(p, "iri")]
    parent_iris = [p.iri for p in parents]
    assert parent_iri in parent_iris


def test_apply_pattern_missing_required_variable(store, pattern):
    """Applying a pattern with missing required variables should fail gracefully."""
    parent_iri = store.create_class(label="Variable", definition="A measured variable")

    # measurement requires: variable, quality, unit, parent — omit quality
    result = pattern.apply_pattern("measurement", {
        "variable": "PM25",
        "unit": "http://example.org/unit",
        "parent": parent_iri,
    })
    # Should return empty list (or error) since required param is missing
    assert result == [] or result is None
```

### 4.2 — Create YAML pattern files

Create directory `ontology-builder-mcp/patterns/` and 4 YAML files.

Create `ontology-builder-mcp/patterns/measurement.yaml`:

```yaml
name: Measurement
description: >
  A variable that measures a quality with a unit.
  Creates a class with existential restrictions on measuresQuality and hasUnit.
params:
  variable:
    type: label
    required: true
    description: Label for the new measurement variable class
  quality:
    type: iri
    required: true
    description: IRI of the quality being measured
  unit:
    type: iri
    required: true
    description: IRI of the unit of measurement
  parent:
    type: iri
    required: true
    description: IRI of the parent class
creates:
  - class: "{variable}"
    parent: "{parent}"
    definition: "Measurement of {variable}"
    restrictions:
      - property: measuresQuality
        type: some
        filler: "{quality}"
      - property: hasUnit
        type: some
        filler: "{unit}"
```

Create `ontology-builder-mcp/patterns/value-partition.yaml`:

```yaml
name: ValuePartition
description: >
  A closed set of categorical values represented as named individuals.
  Creates a class and one individual per value, with owl:oneOf closure.
params:
  class_name:
    type: label
    required: true
    description: Label for the partition class
  values:
    type: label_list
    required: true
    description: List of value labels
  parent:
    type: iri
    required: false
    description: Optional parent class IRI
creates:
  - class: "{class_name}"
    parent: "{parent}"
    closure: "owl:oneOf over all values"
  - individuals: "one per value in {values}"
```

Create `ontology-builder-mcp/patterns/spatial-temporal.yaml`:

```yaml
name: SpatialTemporalVariable
description: >
  A variable with spatial and temporal resolution metadata.
  Creates a class with existential restrictions on hasSpatialResolution
  and hasTemporalResolution.
params:
  variable:
    type: label
    required: true
    description: Label for the new variable class
  parent:
    type: iri
    required: true
    description: IRI of the parent class
  spatial:
    type: iri
    required: true
    description: IRI of the spatial resolution class
  temporal:
    type: iri
    required: true
    description: IRI of the temporal resolution class
creates:
  - class: "{variable}"
    parent: "{parent}"
    definition: "Spatial-temporal variable {variable}"
    restrictions:
      - property: hasSpatialResolution
        type: some
        filler: "{spatial}"
      - property: hasTemporalResolution
        type: some
        filler: "{temporal}"
```

Create `ontology-builder-mcp/patterns/provenance.yaml`:

```yaml
name: ProvenanceAnnotated
description: >
  A variable with source dataset lineage.
  Creates a class with an existential restriction on derivedFrom.
params:
  variable:
    type: label
    required: true
    description: Label for the new variable class
  parent:
    type: iri
    required: true
    description: IRI of the parent class
  dataset:
    type: iri
    required: true
    description: IRI of the source dataset class
creates:
  - class: "{variable}"
    parent: "{parent}"
    definition: "Variable {variable} with provenance tracking"
    restrictions:
      - property: derivedFrom
        type: some
        filler: "{dataset}"
```

### 4.3 — Create engine/pattern.py

Create `ontology-builder-mcp/engine/pattern.py`:

```python
# ontology-builder-mcp/engine/pattern.py
from __future__ import annotations
import os
import yaml
from owlready2 import Thing


class PatternEngine:
    """Load and apply OWL design pattern templates from YAML files."""

    def __init__(self, onto, store, axiom_engine):
        self.onto = onto
        self.store = store
        self.axiom_engine = axiom_engine
        self._patterns_dir = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "patterns"
        )

    def list_patterns(self) -> list[str]:
        """Return list of available pattern names (filename stems)."""
        if not os.path.isdir(self._patterns_dir):
            return []
        return [
            f.replace(".yaml", "").replace(".yml", "")
            for f in sorted(os.listdir(self._patterns_dir))
            if f.endswith((".yaml", ".yml"))
        ]

    def get_pattern(self, name: str) -> dict | None:
        """Load and return a pattern definition by name. Returns None if not found."""
        for ext in (".yaml", ".yml"):
            path = os.path.join(self._patterns_dir, name + ext)
            if os.path.exists(path):
                with open(path) as f:
                    return yaml.safe_load(f)
        return None

    def apply_pattern(self, name: str, variables: dict) -> list[str] | None:
        """Instantiate a design pattern template.

        Args:
            name: Pattern name (e.g., "measurement").
            variables: Dict mapping template parameter names to values (labels or IRIs).

        Returns:
            List of created IRIs, or empty list/None on failure.
        """
        pattern = self.get_pattern(name)
        if pattern is None:
            return None

        # Validate required parameters
        params = pattern.get("params", {})
        for param_name, param_def in params.items():
            if param_def.get("required", False) and param_name not in variables:
                return []

        created_iris = []

        for item in pattern.get("creates", []):
            if "class" not in item:
                continue

            # Substitute variables in class label
            class_label = self._substitute(item["class"], variables)
            parent_ref = self._substitute(item.get("parent", ""), variables)
            definition = self._substitute(item.get("definition", f"Instance of pattern {name}"), variables)

            # Create the class
            iri = self.store.create_class(
                label=class_label,
                definition=definition,
                parent_iri=parent_ref or None,
            )
            if iri is None:
                continue

            created_iris.append(iri)

            # Apply restrictions
            for restriction in item.get("restrictions", []):
                prop_label = restriction["property"]
                rtype = restriction["type"]
                filler_ref = self._substitute(restriction["filler"], variables)

                self.axiom_engine.add_restriction(
                    class_iri=iri,
                    property_label=prop_label,
                    restriction_type=rtype,
                    filler_iri_or_value=filler_ref,
                )

        return created_iris

    def create_value_partition(
        self,
        class_label: str,
        values: list[str],
        parent_iri: str | None = None,
    ) -> dict:
        """Create a closed set of named individuals (value partition).

        Creates:
        - A parent class for the partition
        - One NamedIndividual per value
        - owl:oneOf closure on the class

        Args:
            class_label: Label for the partition class.
            values: List of value labels (each becomes a NamedIndividual).
            parent_iri: Optional parent class IRI.

        Returns:
            {"class_iri": str, "individual_iris": list[str]}
        """
        # Create the partition class
        class_iri = self.store.create_class(
            label=class_label,
            definition=f"Value partition: {', '.join(values)}",
            parent_iri=parent_iri,
        )

        individual_iris = []
        with self.onto:
            partition_cls = self.onto[class_label]

            # Create individuals
            individuals = []
            for val_label in values:
                ind = partition_cls(val_label)
                ind.label = [val_label]
                individuals.append(ind)
                individual_iris.append(ind.iri)

            # Add owl:oneOf closure — make the class equivalent to the enumeration
            from owlready2 import OneOf
            partition_cls.equivalent_to.append(OneOf(individuals))

        return {
            "class_iri": class_iri,
            "individual_iris": individual_iris,
        }

    @staticmethod
    def _substitute(template: str, variables: dict) -> str:
        """Replace {var} placeholders with values from variables dict."""
        result = template
        for key, value in variables.items():
            result = result.replace(f"{{{key}}}", str(value))
        return result
```

### 4.4 — Run tests

```bash
cd ontology-builder-mcp && python -m pytest tests/test_pattern.py -v
```

Expected: all 8 tests pass.

### 4.5 — Commit

```bash
cd ontology-builder-mcp && git add engine/pattern.py patterns/ tests/test_pattern.py && git commit -m "feat: add PatternEngine with 4 YAML design pattern templates

TDD — tests first. Covers:
- list/get/apply patterns from YAML
- Measurement, value-partition, spatial-temporal, provenance patterns
- Value partition with owl:oneOf closure and named individuals
- Missing required variable validation"
```

---

## Task 5: Wire 7 New Tools into server.py

### Overview
Import the 4 new engine modules and register 7 new `@mcp.tool()` functions in `server.py`. Update `models/schemas.py` to add a `REASONER_ERROR` code. Update `test_server.py` to verify new tool registration.

### Steps

- [ ] **5.1** Update `tests/test_server.py` with new tool assertions
- [ ] **5.2** Update `models/schemas.py` to add `REASONER_ERROR` to `ToolError.code`
- [ ] **5.3** Update `server.py` with 7 new tools
- [ ] **5.4** Run tests and verify all pass
- [ ] **5.5** Commit

### 5.1 — Update test_server.py

Edit `ontology-builder-mcp/tests/test_server.py` — add a new test function at the end:

```python
# ADD to the end of ontology-builder-mcp/tests/test_server.py

def test_server_has_axiom_tools(server):
    tool_names = _tool_names(server)
    assert "add_restriction" in tool_names
    assert "add_disjoint" in tool_names
    assert "add_import" in tool_names


def test_server_has_pattern_tools(server):
    tool_names = _tool_names(server)
    assert "create_value_partition" in tool_names
    assert "apply_pattern" in tool_names


def test_server_has_reasoner_tool(server):
    tool_names = _tool_names(server)
    assert "run_reasoner" in tool_names


def test_server_has_sparql_tool(server):
    tool_names = _tool_names(server)
    assert "sparql_query" in tool_names
```

### 5.2 — Update models/schemas.py

Edit `ontology-builder-mcp/models/schemas.py` — update the `ToolError.code` field regex to include `REASONER_ERROR`:

Replace:
```python
    code: str = Field(..., pattern="^(NOT_FOUND|DUPLICATE|VALIDATION_ERROR|EXTERNAL_API_ERROR|PERSISTENCE_ERROR)$")
```

With:
```python
    code: str = Field(..., pattern="^(NOT_FOUND|DUPLICATE|VALIDATION_ERROR|EXTERNAL_API_ERROR|PERSISTENCE_ERROR|REASONER_ERROR|SPARQL_ERROR|PATTERN_ERROR)$")
```

### 5.3 — Update server.py

Edit `ontology-builder-mcp/server.py`. Add imports at the top (after existing engine imports):

```python
from engine.axiom import AxiomEngine
from engine.reasoner import ReasonerEngine
from engine.sparql import SparqlEngine
from engine.pattern import PatternEngine
```

Inside `create_server()`, after the existing `export = ExportEngine(onto, store)` line, add engine instantiation:

```python
    axiom = AxiomEngine(onto, store)
    reasoner = ReasonerEngine(onto)
    sparql_engine = SparqlEngine(onto)
    pattern = PatternEngine(onto, store, axiom)
```

Then, before the `# --- Export tools ---` comment block, add the new tool sections:

```python
    # --- Axiom tools ---

    @mcp.tool()
    def add_restriction(class_iri: str, property_label: str, restriction_type: str, filler_iri: str, cardinality: int = -1) -> str:
        """Add an OWL restriction to a class. restriction_type: some, all, exact, min, max."""
        card = cardinality if cardinality >= 0 else None
        ok = axiom.add_restriction(
            class_iri=class_iri,
            property_label=property_label,
            restriction_type=restriction_type,
            filler_iri_or_value=filler_iri,
            cardinality=card,
        )
        if not ok:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class, property, or filler not found")).model_dump_json()
        return ToolResponse(success=True, data={"class_iri": class_iri, "restriction_type": restriction_type}).model_dump_json()

    @mcp.tool()
    def add_disjoint(class_iris: str) -> str:
        """Declare a set of sibling classes as mutually disjoint. class_iris is a JSON array of IRIs."""
        try:
            iris = json.loads(class_iris)
        except ValueError as e:
            return ToolResponse(success=False, error=ToolError(code="VALIDATION_ERROR", message=f"Invalid JSON: {e}")).model_dump_json()
        ok = axiom.add_disjoint(iris)
        if not ok:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="One or more classes not found")).model_dump_json()
        return ToolResponse(success=True, data={"disjoint_classes": iris}).model_dump_json()

    @mcp.tool()
    def add_import(ontology_iri: str) -> str:
        """Add owl:imports declaration to the ontology header."""
        ok = axiom.add_import(ontology_iri)
        if not ok:
            return ToolResponse(success=False, error=ToolError(code="VALIDATION_ERROR", message="Failed to add import")).model_dump_json()
        return ToolResponse(success=True, data={"imported": ontology_iri}).model_dump_json()

    # --- Pattern tools ---

    @mcp.tool()
    def create_value_partition(class_label: str, values: str, parent_iri: str = "") -> str:
        """Create a closed set of named individuals (value partition). values is a JSON array of labels."""
        try:
            val_list = json.loads(values)
        except ValueError as e:
            return ToolResponse(success=False, error=ToolError(code="VALIDATION_ERROR", message=f"Invalid JSON: {e}")).model_dump_json()
        result = pattern.create_value_partition(
            class_label=class_label,
            values=val_list,
            parent_iri=parent_iri or None,
        )
        return ToolResponse(success=True, data=result).model_dump_json()

    @mcp.tool()
    def apply_pattern(pattern_name: str, variables: str) -> str:
        """Instantiate a design pattern template. variables is a JSON object mapping template vars to values."""
        try:
            var_dict = json.loads(variables)
        except ValueError as e:
            return ToolResponse(success=False, error=ToolError(code="VALIDATION_ERROR", message=f"Invalid JSON: {e}")).model_dump_json()
        result = pattern.apply_pattern(pattern_name, var_dict)
        if result is None:
            return ToolResponse(success=False, error=ToolError(code="PATTERN_ERROR", message=f"Pattern '{pattern_name}' not found")).model_dump_json()
        if result == []:
            return ToolResponse(success=False, error=ToolError(code="PATTERN_ERROR", message="Missing required pattern variables")).model_dump_json()
        return ToolResponse(success=True, data={"created_iris": result}).model_dump_json()

    # --- Reasoner tool ---

    @mcp.tool()
    def run_reasoner(infer_property_values: bool = True) -> str:
        """Run HermiT DL reasoner. Returns consistency report with unsatisfiable classes."""
        result = reasoner.run(infer_property_values=infer_property_values)
        if "error" in result:
            return ToolResponse(success=False, error=ToolError(code="REASONER_ERROR", message=result["error"])).model_dump_json()
        return ToolResponse(success=True, data=result).model_dump_json()

    # --- SPARQL tool ---

    @mcp.tool()
    def sparql_query(query: str, format: str = "json") -> str:
        """Execute SPARQL SELECT/ASK against the ontology. Pre-bound prefixes: spaceo, skos, dcterms, owl, rdfs, rdf."""
        try:
            result = sparql_engine.query(query, format)
            return ToolResponse(success=True, data=result).model_dump_json()
        except Exception as e:
            return ToolResponse(success=False, error=ToolError(code="SPARQL_ERROR", message=str(e))).model_dump_json()
```

The full updated `server.py` should have the new imports at the top and the new tool blocks inserted after the existing Store/Query tools and before the Export tools section.

### 5.4 — Run tests

```bash
cd ontology-builder-mcp && python -m pytest tests/ -v
```

Expected: all existing tests still pass, plus 4 new test_server.py tests pass (test_server_has_axiom_tools, test_server_has_pattern_tools, test_server_has_reasoner_tool, test_server_has_sparql_tool).

### 5.5 — Commit

```bash
cd ontology-builder-mcp && git add server.py models/schemas.py tests/test_server.py && git commit -m "feat: wire 7 new MCP tools into server.py

Tools added: add_restriction, add_disjoint, add_import,
create_value_partition, apply_pattern, run_reasoner, sparql_query.
Updated ToolError codes for new error types."
```

---

## Task 6: 6 Workflow Skills

### Overview
Delete all 13 existing `.claude/skills/*.md` files and create 6 new workflow-phase skills: scope, capture, model, integrate, evaluate, release.

### Steps

- [ ] **6.1** Delete all 13 existing skill files
- [ ] **6.2** Create `scope.md`
- [ ] **6.3** Create `capture.md`
- [ ] **6.4** Create `model.md`
- [ ] **6.5** Create `integrate.md`
- [ ] **6.6** Create `evaluate.md`
- [ ] **6.7** Create `release.md`
- [ ] **6.8** Commit

### 6.1 — Delete existing skills

```bash
rm .claude/skills/add-concept.md \
   .claude/skills/search-ontology.md \
   .claude/skills/cross-reference.md \
   .claude/skills/export-ontology.md \
   .claude/skills/validate-ontology.md \
   .claude/skills/ingest-dictionary.md \
   .claude/skills/normalize-variables.md \
   .claude/skills/build-hierarchy.md \
   .claude/skills/ontology-orchestrator.md \
   .claude/skills/define-scope.md \
   .claude/skills/add-relationship.md \
   .claude/skills/run-reasoner.md \
   .claude/skills/review-hierarchy.md
```

### 6.2 — Create scope.md

Create `.claude/skills/scope.md`:

```markdown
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
```

### 6.3 — Create capture.md

Create `.claude/skills/capture.md`:

```markdown
# Capture — Phase 2: Add Concepts to the Ontology

## Purpose
Add individual concepts (OWL classes) to the ontology with full metadata, cross-referencing, and proper hierarchy placement. This covers the work of extracting terms from sources and creating well-annotated classes.

## When to Use
- User provides a concept, variable, or term to add
- User says "add X to the ontology", "create a class for X"
- Batch importing from a data dictionary or source list

## Process

### Step 1: Check for Duplicates
- Call `search_classes` with exact label match
- Call `find_similar` with label + definition (threshold 0.5)

If exact match found: present it, ask — merge, skip, or create anyway?
If near-duplicate found: show with IRI, ask user to confirm intent.

### Step 2: Cross-Reference External Ontologies
- Call `lookup_bioportal` with concept name
- Call `lookup_ols` if BioPortal returns no strong matches

Present alignment options:
- **REUSE** (owl:equivalentClass) — exact match in external ontology
- **EXTEND** — create as subclass of external concept
- **SEE ALSO** (rdfs:seeAlso) — related but not equivalent
- **INDEPENDENT** — no cross-reference

### Step 3: Determine Hierarchy Placement
If parent not specified:
- Call `get_hierarchy` to inspect current tree
- Suggest best-fit parent based on definition
- Ask user to confirm

If no suitable parent exists: offer to create intermediate class first.

### Step 4: Create the Class
Call `create_class` with:
- **label:** CamelCase form
- **definition:** clear, human-readable
- **parent_iri:** confirmed parent
- **source:** source dataset/reference
- **annotations:** spaceo:originalName, spaceo:confidence, spaceo:approvalMethod, etc.

If user chose REUSE: call `import_external_class` with link_type="equivalent"
If user chose SEE ALSO: call `create_class` then `add_annotation` with rdfs:seeAlso

### Step 5: Verify
Call `get_class` to confirm creation. Report: IRI, parent, annotations, cross-references.

### Batch Mode
For multiple concepts, loop Steps 1-5. Use `import_batch` for high-throughput ingestion. Always check for duplicates first.

## Annotation Requirements
Every class MUST have: rdfs:label, skos:definition, dcterms:created
Every class SHOULD have: dcterms:source, spaceo:originalName, spaceo:confidence, spaceo:approvalMethod

## Available MCP Tools
- `create_class` — create a new OWL class
- `get_class` — retrieve class details
- `search_classes` — find existing classes
- `find_similar` — fuzzy duplicate detection
- `lookup_bioportal` — BioPortal cross-reference
- `lookup_ols` — OLS cross-reference
- `import_external_class` — import with equivalence
- `add_annotation` — add/update annotations
- `get_hierarchy` — inspect class tree
- `import_batch` — bulk import variables
```

### 6.4 — Create model.md

Create `.claude/skills/model.md`:

```markdown
# Model — Phase 3: Structure Concepts Formally

## Purpose
Add formal OWL semantics to captured concepts: restrictions (existential, universal, cardinality), disjointness, properties, and design patterns. This transforms a flat taxonomy into a rich ontology.

## When to Use
- User says "add restrictions", "make these disjoint", "apply pattern"
- After capturing concepts (Phase 2), when structure is needed
- User wants to formally model relationships between concepts

## Process

### Step 1: Identify Modeling Needs
Review existing hierarchy:
- Call `get_hierarchy` for overview
- Call `list_properties` on key classes
- Call `validate_ontology` to find structural gaps

Determine what formal semantics are needed:
- **Restrictions:** "every X has some Y" → existential; "only Y" → universal
- **Cardinality:** "exactly 1 unit" → exact; "at least 1 source" → min
- **Disjointness:** sibling classes that cannot overlap
- **Patterns:** recurring structures (measurement, value partition, spatial-temporal)

### Step 2: Create Properties (if needed)
Call `create_property` for each needed property:
- **Object properties:** link classes to classes (e.g., hasAgent, measuresQuality)
- **Data properties:** link classes to literals (e.g., hasValue, hasName)

### Step 3: Add Restrictions
Call `add_restriction` for each axiom:
- `restriction_type="some"` — existential (hasAgent some Chemical)
- `restriction_type="all"` — universal (hasAgent only Chemical)
- `restriction_type="exact"` — exact cardinality (hasUnit exactly 1)
- `restriction_type="min"` — minimum cardinality
- `restriction_type="max"` — maximum cardinality

### Step 4: Add Disjointness
Call `add_disjoint` with JSON array of sibling class IRIs.
Apply to every set of siblings that should not overlap.

### Step 5: Apply Design Patterns
For recurring structures, use `apply_pattern`:
- **measurement:** variable with quality + unit
- **value-partition:** closed set of categorical values
- **spatial-temporal:** variable with resolution metadata
- **provenance:** variable with dataset lineage

Or call `create_value_partition` directly for enumerated types.

Use `list_patterns` to see available patterns.

### Step 6: Verify
- Call `get_class` on modified classes to verify restrictions
- Call `validate_ontology` for structural issues
- Call `run_reasoner` to check logical consistency

## Available MCP Tools
- `create_property` — create data/object properties
- `add_restriction` — add OWL restriction axioms
- `add_disjoint` — declare mutual disjointness
- `apply_pattern` — instantiate design pattern
- `create_value_partition` — create enumerated type
- `list_properties` — list properties on a class
- `get_hierarchy` — inspect class tree
- `get_class` — check class details
- `validate_ontology` — structural validation
- `run_reasoner` — DL consistency check
```

### 6.5 — Create integrate.md

Create `.claude/skills/integrate.md`:

```markdown
# Integrate — Phase 4: Connect to External Ontologies

## Purpose
Align the local ontology with external standards: add owl:imports, establish equivalence/seeAlso links, merge overlapping concepts, and resolve conflicts. Ensures interoperability.

## When to Use
- User says "align with ENVO", "import BFO", "map to external ontology"
- After modeling (Phase 3), when external alignment is needed
- User wants to merge two versions or resolve duplicate concepts

## Process

### Step 1: Add owl:imports
Call `add_import` for each external ontology to formally import:
- Upper ontologies (BFO, PATO, UO)
- Domain ontologies (ENVO, CHEBI, EFO)

### Step 2: Establish Cross-References
For each local class that has an external equivalent:
- Call `lookup_bioportal` or `lookup_ols` to find matches
- Call `import_external_class` with link_type="equivalent" for exact matches
- Call `add_annotation` with rdfs:seeAlso for related-but-not-equivalent concepts
- Call `get_external_class` for detailed external class information

### Step 3: Batch Cross-Reference
For efficiency with many classes:
- Call `prefetch_xref` with comma-separated labels and target ontologies
- Iterate through results and establish links

### Step 4: Merge Duplicates
If overlapping concepts exist between local and imported:
- Call `propose_merge` to preview the merge
- Call `execute_merge` to combine (user chooses which survives)
- Call `diff_ontologies` to compare versions before/after

### Step 5: Verify Integration
- Call `validate_ontology` to check for broken references
- Call `run_reasoner` to verify consistency after imports
- Call `sparql_query` to verify cross-references exist:
  ```sparql
  SELECT ?local ?external WHERE {
    ?local owl:equivalentClass ?external .
    FILTER(STRSTARTS(STR(?external), "http://purl.obolibrary.org"))
  }
  ```

## Available MCP Tools
- `add_import` — add owl:imports declaration
- `lookup_bioportal` — search BioPortal
- `lookup_ols` — search OLS
- `get_external_class` — fetch external class details
- `import_external_class` — import with equivalence/seeAlso
- `prefetch_xref` — batch pre-fetch cross-references
- `propose_merge` — preview merge of two classes
- `execute_merge` — execute merge
- `diff_ontologies` — compare two OWL files
- `add_annotation` — add rdfs:seeAlso links
- `validate_ontology` — check for issues
- `run_reasoner` — consistency check
- `sparql_query` — verify cross-references via SPARQL
```

### 6.6 — Create evaluate.md

Create `.claude/skills/evaluate.md`:

```markdown
# Evaluate — Phase 5: Validate and Test the Ontology

## Purpose
Verify the ontology is correct (logically consistent, structurally sound) and useful (answers competency questions, meets coverage goals). Run the reasoner, execute SPARQL competency question tests, and review quality metrics.

## When to Use
- User says "validate", "check consistency", "test the ontology", "run reasoner"
- After modeling/integration, before release
- User wants quality metrics or competency question verification

## Process

### Step 1: Structural Validation
Call `validate_ontology` to detect:
- Missing rdfs:label
- Missing skos:definition
- Orphan classes (no parents, no children)
- Annotation completeness

### Step 2: Run DL Reasoner
Call `run_reasoner` to check:
- **Consistency:** is the ontology logically consistent?
- **Unsatisfiable classes:** which classes have contradictory axioms?
- **Inferred subsumptions:** what new parent-child relationships did the reasoner discover?

If inconsistent: identify the problematic axioms and suggest fixes.

### Step 3: Test Competency Questions via SPARQL
For each competency question from Phase 1, write a SPARQL query and run it:

Call `sparql_query` with the SPARQL string. Example:
```sparql
# CQ: What variables measure air quality?
SELECT ?var ?label WHERE {
  ?var rdfs:subClassOf* spaceo:AirQuality .
  ?var rdfs:label ?label .
}
```

Report which CQs pass (non-empty results) and which fail.

### Step 4: Review Quality Metrics
Call `get_stats` for:
- Class count
- Maximum depth
- Property count
- Source coverage

Assess whether metrics meet project goals.

### Step 5: Spot-Check Key Classes
For 3-5 important classes, call `get_class` and verify:
- Definition is clear and accurate
- Parent is correct
- Restrictions make sense
- Cross-references are present

### Step 6: Generate Evaluation Report
Summarize findings:
1. Reasoner result (consistent/inconsistent)
2. Structural validation warnings count
3. CQ pass/fail table
4. Quality metrics
5. Recommended fixes (if any)

## Available MCP Tools
- `validate_ontology` — structural checks
- `run_reasoner` — DL consistency + inferred subsumptions
- `sparql_query` — SPARQL CQ testing
- `get_stats` — quality metrics
- `get_class` — spot-check individual classes
- `get_hierarchy` — review tree structure
- `get_children` — check specific subtrees
- `get_ancestors` — verify lineage
- `list_properties` — review property assignments
```

### 6.7 — Create release.md

Create `.claude/skills/release.md`:

```markdown
# Release — Phase 6: Export and Ship

## Purpose
Export the ontology in standard formats, generate documentation catalogs, create version snapshots, and prepare for distribution. This is the final phase before publication.

## When to Use
- User says "export", "release", "ship", "generate Turtle file"
- After evaluation (Phase 5), when the ontology is ready
- User wants documentation or catalog output

## Process

### Step 1: Final Validation
Run a quick pre-release check:
- Call `validate_ontology` — must have zero errors (warnings acceptable)
- Call `run_reasoner` — must be consistent
- Call `get_stats` — record metrics for release notes

### Step 2: Export OWL Files
Call `export_owl` with desired format(s):
- **Turtle** (default, recommended): `format="turtle"`
- **RDF/XML**: `format="rdfxml"`
- **N-Triples**: `format="ntriples"`
- **JSON-LD**: `format="jsonld"`

Specify output_path or use defaults. The export engine remaps local annotation IRIs to standard vocabulary IRIs (skos:definition, dcterms:source, etc.).

### Step 3: Generate Human-Readable Catalog
Call `export_catalog` with desired format:
- **Markdown**: `format="markdown"` — best for documentation
- **JSON**: `format="json"` — best for programmatic use
- **YAML**: `format="yaml"` — best for config/review

### Step 4: Verify Export
Use `sparql_query` on the exported file (or the in-memory ontology) to spot-check:
```sparql
SELECT (COUNT(?cls) AS ?count) WHERE { ?cls a owl:Class }
```

### Step 5: Prepare Release Notes
Compile:
1. Version number
2. Class count, property count, max depth
3. External ontologies imported
4. Major changes since last version (use `diff_ontologies` if previous version exists)
5. Known limitations

### Output
Provide the user with:
- Path to exported OWL file(s)
- Path to catalog file
- Summary statistics
- Release notes draft

## Available MCP Tools
- `export_owl` — serialize to Turtle/RDF-XML/N-Triples/JSON-LD
- `export_catalog` — generate Markdown/JSON/YAML catalog
- `validate_ontology` — pre-release check
- `run_reasoner` — consistency check
- `get_stats` — metrics for release notes
- `diff_ontologies` — compare with previous version
- `sparql_query` — spot-check exported content
```

### 6.8 — Commit

```bash
cd /Users/xinghe/Desktop/ontology-builder-agent && git add -A .claude/skills/ && git commit -m "refactor: replace 13 tool-level skills with 6 workflow-phase skills

New skills: scope, capture, model, integrate, evaluate, release.
Deleted: add-concept, search-ontology, cross-reference, export-ontology,
validate-ontology, ingest-dictionary, normalize-variables, build-hierarchy,
ontology-orchestrator, define-scope, add-relationship, run-reasoner,
review-hierarchy."
```

---

## Task 7: Exposome Layer

### Overview
Create a `.claude/skills/exposome/` subdirectory with domain-specific configuration and skills that build on the core MCP tools. These are separated from the domain-agnostic workflow skills.

### Steps

- [ ] **7.1** Create `exposome/` directory
- [ ] **7.2** Create `domain.yaml`
- [ ] **7.3** Create `ingest-dictionary.md`
- [ ] **7.4** Create `normalize-variables.md`
- [ ] **7.5** Create `build-hierarchy.md`
- [ ] **7.6** Create `orchestrator.md`
- [ ] **7.7** Commit

### 7.1 — Create directory

```bash
mkdir -p /Users/xinghe/Desktop/ontology-builder-agent/.claude/skills/exposome
```

### 7.2 — Create domain.yaml

Create `.claude/skills/exposome/domain.yaml`:

```yaml
# Exposome Domain Configuration
# This file configures the exposome-specific layer on top of the core ontologist agent.

namespace: "http://spacescans.org/ontology/spaceo#"
ontology_label: "SpacEO Exposome Ontology"
version: "0.2.0"

upper_ontology:
  iri: "http://purl.obolibrary.org/obo/bfo.owl"
  label: "Basic Formal Ontology (BFO)"

target_ontologies:
  - id: ENVO
    iri: "http://purl.obolibrary.org/obo/envo.owl"
    label: "Environment Ontology"
    use: "Environmental context, biomes, habitats"
  - id: CHEBI
    iri: "http://purl.obolibrary.org/obo/chebi.owl"
    label: "Chemical Entities of Biological Interest"
    use: "Chemical substances, pollutants"
  - id: EFO
    iri: "http://www.ebi.ac.uk/efo/efo.owl"
    label: "Experimental Factor Ontology"
    use: "Experimental variables, measurements"
  - id: PATO
    iri: "http://purl.obolibrary.org/obo/pato.owl"
    label: "Phenotype And Trait Ontology"
    use: "Qualities, measurements"
  - id: UO
    iri: "http://purl.obolibrary.org/obo/uo.owl"
    label: "Units of Measurement Ontology"
    use: "Measurement units"
  - id: ExO
    iri: "http://purl.obolibrary.org/obo/exo.owl"
    label: "Exposure Ontology"
    use: "Exposure events, stressors"

naming_conventions:
  class_style: CamelCase
  property_style: lowerCamelCase
  individual_style: CamelCase
  examples:
    class: "AirQualityIndex, ParticulateMatter25"
    property: "hasUnit, measuresQuality, derivedFrom"
    individual: "MicrogramsPerCubicMeter, CensusTract"

annotation_requirements:
  required:
    - "rdfs:label"
    - "skos:definition"
    - "dcterms:created"
  recommended:
    - "dcterms:source"
    - "spaceo:originalName"
    - "spaceo:confidence"
    - "spaceo:approvalMethod"
    - "spaceo:spatialResolution"
    - "spaceo:temporalResolution"

spatial_resolutions:
  - point
  - grid_250m
  - grid_500m
  - grid_800m
  - grid_1km
  - grid_4km
  - census_block_group
  - census_tract
  - zcta5
  - county
  - state
  - national
  - global

temporal_resolutions:
  - sub_daily
  - daily
  - biweekly
  - monthly
  - annual
  - multi_year
  - static

top_level_categories:
  - label: AirQuality
    definition: "Variables related to ambient air quality and atmospheric pollutants"
  - label: WaterQuality
    definition: "Variables related to water contamination and quality"
  - label: LandUse
    definition: "Variables related to land use, land cover, and built environment"
  - label: Climate
    definition: "Variables related to temperature, precipitation, and climate patterns"
  - label: SocialEnvironment
    definition: "Variables related to social determinants and neighborhood characteristics"
  - label: Noise
    definition: "Variables related to noise exposure and acoustic environment"
  - label: GreenSpace
    definition: "Variables related to vegetation, parks, and natural environment"
```

### 7.3 — Create ingest-dictionary.md

Create `.claude/skills/exposome/ingest-dictionary.md`:

```markdown
# Ingest Dictionary — Exposome Domain Skill

## Purpose
Parse a data dictionary (CSV, Excel, PDF, or web page) and extract variable definitions into structured records suitable for ontology import.

## When to Use
- User provides a data dictionary file or URL
- User says "ingest this dictionary", "parse these variables", "import from [dataset]"

## Process

### Step 1: Identify Source Format
Determine the format: CSV, Excel (xlsx), PDF, web page, NetCDF metadata, API documentation.

### Step 2: Extract Variables
For each variable/field in the dictionary, extract:
- **original_name**: exact name as it appears in the source
- **description**: definition or description text
- **unit**: unit of measurement (if specified)
- **data_type**: integer, float, string, boolean, categorical
- **spatial_resolution**: spatial granularity (if specified)
- **temporal_resolution**: temporal granularity (if specified)
- **temporal_coverage**: time range (if specified)
- **coding_system**: any coding scheme referenced

### Step 3: Structure as VariableExtractionRecords
Create a JSON array of extraction records following the schema:
```json
{
  "original_name": "pm25_annual",
  "description": "Annual average PM2.5 concentration",
  "unit": "ug/m3",
  "data_type": "float",
  "source_dataset": "ACAG_V5",
  "source_format": "netcdf",
  "spatial_resolution": "grid_1km",
  "temporal_resolution": "annual",
  "temporal_coverage": "1998-2022",
  "coding_system": null,
  "raw_context": "Original column header and any notes",
  "confidence": 0.95
}
```

### Step 4: Assign Confidence Scores
- **0.9-1.0**: clear name + clear definition + unit specified
- **0.7-0.89**: clear name + partial definition
- **0.5-0.69**: ambiguous name or missing definition
- **< 0.5**: unclear, needs human review

### Step 5: Output
Present the extracted records to the user for review. Flag any low-confidence extractions.

The output feeds into the **normalize-variables** skill (next step) or directly into `import_batch`.

## Reference
- Domain config: `.claude/skills/exposome/domain.yaml`
- Schema: `models/schemas.py` — `VariableExtractionRecord`
```

### 7.4 — Create normalize-variables.md

Create `.claude/skills/exposome/normalize-variables.md`:

```markdown
# Normalize Variables — Exposome Domain Skill

## Purpose
Standardize extracted variable records: canonicalize names to CamelCase, map units to UCUM, assign spatial/temporal resolution from canonical lists, and determine data types.

## When to Use
- After ingesting a data dictionary (ingest-dictionary skill)
- User says "normalize these variables", "standardize units"
- Before batch import into the ontology

## Process

### Step 1: Canonicalize Names
Convert original_name to CamelCase label:
- `pm25_annual` → `PM25Annual`
- `mean_temperature_celsius` → `MeanTemperatureCelsius`
- `NO2_ppb` → `NO2Ppb`

Rules:
- Remove underscores, hyphens; capitalize word boundaries
- Preserve known abbreviations (PM25, NO2, SO2, CO, O3)
- Remove units from names (they go in annotations)

### Step 2: Map Spatial Resolution
Map free-text spatial descriptions to canonical values from domain.yaml:
- "1 km grid" → `grid_1km`
- "census tract level" → `census_tract`
- "county" → `county`
- "ZIP code" → `zcta5`

Valid values: point, grid_250m, grid_500m, grid_800m, grid_1km, grid_4km, census_block_group, census_tract, zcta5, county, state, national, global

### Step 3: Map Temporal Resolution
Map free-text temporal descriptions to canonical values:
- "yearly" → `annual`
- "monthly average" → `monthly`
- "daily" → `daily`
- "one-time" → `static`

Valid values: sub_daily, daily, biweekly, monthly, annual, multi_year, static

### Step 4: Standardize Units
Convert to UCUM notation where possible:
- "micrograms per cubic meter" → `ug/m3`
- "parts per billion" → `ppb`
- "degrees Celsius" → `Cel`
- "percent" → `%`
- "count" → `1` (dimensionless)

### Step 5: Suggest Parent Class
Based on the variable's description and domain.yaml top_level_categories, suggest a parent:
- Pollutant concentration → AirQuality
- Temperature/precipitation → Climate
- Land use fraction → LandUse
- Demographic indicator → SocialEnvironment

Use `search_classes` and `find_similar` to check if a suitable parent already exists.

### Step 6: Output
Return normalized records ready for `import_batch` or individual `create_class` calls.

## Reference
- Domain config: `.claude/skills/exposome/domain.yaml`
- Canonical resolutions: `models/schemas.py` — `SPATIAL_RESOLUTIONS`, `TEMPORAL_RESOLUTIONS`
```

### 7.5 — Create build-hierarchy.md

Create `.claude/skills/exposome/build-hierarchy.md`:

```markdown
# Build Hierarchy — Exposome Domain Skill

## Purpose
Batch-create an OWL class hierarchy from a set of normalized variable records. Groups variables under top-level categories, creates intermediate classes as needed, and applies restrictions and disjointness.

## When to Use
- After normalizing variables (normalize-variables skill)
- User says "build the hierarchy", "create classes for these variables"
- Processing a large batch of variables (10+)

## Process

### Step 1: Review Current State
- Call `get_hierarchy` to see what already exists
- Call `get_stats` for current counts
- Identify which top-level categories from domain.yaml exist

### Step 2: Create Missing Top-Level Categories
For each category in domain.yaml.top_level_categories, check if it exists:
- Call `search_classes` with exact match
- If missing, call `create_class` with the category label and definition

### Step 3: Group Variables by Category
Sort normalized variables into their suggested parent categories. For each group:
- If > 5 variables, consider creating an intermediate class (e.g., AirQuality → ParticulateMatter → PM25, PM10)
- If 1-5 variables, attach directly to the top-level category

### Step 4: Batch Create Classes
For each variable, call `create_class` with:
- label (CamelCase)
- definition
- parent_iri (determined in Step 3)
- source (source_dataset)
- original_name
- annotations: confidence, spatialResolution, temporalResolution

Alternatively, use `import_batch` for bulk creation.

### Step 5: Add Restrictions
For variables with known properties:
- Call `add_restriction` with "some" for measuresQuality, hasUnit, derivedFrom
- Apply the `measurement` pattern via `apply_pattern` for variables with quality + unit

### Step 6: Add Disjointness
For each set of sibling classes under the same parent:
- Call `add_disjoint` with their IRIs
- This ensures air quality, water quality, land use, etc. are mutually exclusive

### Step 7: Verify
- Call `get_hierarchy` to review the complete tree
- Call `validate_ontology` to check for issues
- Call `get_stats` to report final counts

## Available MCP Tools
- `create_class` — create individual classes
- `import_batch` — bulk create variables
- `create_property` — create needed properties
- `add_restriction` — add OWL restrictions
- `add_disjoint` — declare disjointness
- `apply_pattern` — apply design patterns
- `get_hierarchy` — review tree
- `get_stats` — count metrics
- `validate_ontology` — check quality
- `search_classes` — find existing classes

## Reference
- Domain config: `.claude/skills/exposome/domain.yaml`
```

### 7.6 — Create orchestrator.md

Create `.claude/skills/exposome/orchestrator.md`:

```markdown
# Orchestrator — Exposome Full Pipeline

## Purpose
Coordinate the full exposome ontology-building pipeline from raw data dictionaries to a validated, exported OWL ontology. Calls the core workflow skills (scope → capture → model → integrate → evaluate → release) with exposome-specific configuration.

## When to Use
- User says "build the exposome ontology", "run the full pipeline"
- User provides one or more data dictionaries and wants end-to-end processing
- User wants to rebuild or extend the ontology from scratch

## Pipeline

### Phase 1: Scope (if starting fresh)
If the ontology is empty or user requests scoping:
- Load domain.yaml for namespace, target ontologies, naming conventions
- Create top-level categories from domain.yaml.top_level_categories
- Use the **scope** skill for competency questions and skeleton

### Phase 2: Ingest
For each data dictionary provided:
1. Call **ingest-dictionary** skill to extract variable records
2. Call **normalize-variables** skill to standardize records
3. Present extraction summary: N variables, confidence distribution, flagged items

### Phase 3: Build
Use **build-hierarchy** skill to:
1. Group variables by category
2. Batch create classes with `import_batch` or `create_class`
3. Add properties, restrictions, and disjointness

### Phase 4: Cross-Reference
Use the **integrate** skill to:
1. Add owl:imports for target ontologies from domain.yaml
2. Cross-reference key classes against ENVO, CHEBI, EFO
3. Establish owl:equivalentClass links for strong matches

### Phase 5: Validate
Use the **evaluate** skill to:
1. Run structural validation
2. Run HermiT reasoner
3. Test competency questions via SPARQL
4. Report quality metrics

### Phase 6: Export
Use the **release** skill to:
1. Export Turtle file
2. Generate Markdown catalog
3. Produce release notes

### Error Handling
- If ingest confidence < 0.5 on any variable: pause and ask user
- If reasoner finds inconsistency: identify problematic axioms, suggest fixes, pause
- If external API (BioPortal/OLS) is unavailable: skip cross-referencing, warn user
- After each phase: report summary, ask user to confirm before proceeding

### Progress Tracking
After each phase, report:
- Phase name completed
- Classes added/modified
- Current total class count
- Any warnings or issues

## Reference
- Domain config: `.claude/skills/exposome/domain.yaml`
- Core skills: scope, capture, model, integrate, evaluate, release
- Exposome skills: ingest-dictionary, normalize-variables, build-hierarchy
```

### 7.7 — Commit

```bash
cd /Users/xinghe/Desktop/ontology-builder-agent && git add .claude/skills/exposome/ && git commit -m "feat: add exposome domain layer with config and 4 skills

New files:
- domain.yaml: namespace, target ontologies, naming conventions
- ingest-dictionary.md: parse data dictionaries
- normalize-variables.md: standardize units/types
- build-hierarchy.md: batch class creation
- orchestrator.md: full pipeline coordinator"
```

---

## Task 8: Integration Test

### Overview
Create an end-to-end test that exercises the full core workflow: create hierarchy, add properties, add restrictions, add disjointness, run SPARQL, export Turtle, and verify the exported content.

### Steps

- [ ] **8.1** Write `tests/test_core_workflow.py`
- [ ] **8.2** Run the full test suite
- [ ] **8.3** Commit

### 8.1 — Write test_core_workflow.py

Create `ontology-builder-mcp/tests/test_core_workflow.py`:

```python
# ontology-builder-mcp/tests/test_core_workflow.py
"""End-to-end integration test: full core workflow from empty ontology to Turtle export."""
import os
import tempfile
import pytest
from engine.store import OntologyStore
from engine.query import QueryEngine
from engine.axiom import AxiomEngine
from engine.sparql import SparqlEngine
from engine.export import ExportEngine


@pytest.fixture
def store(temp_onto):
    return OntologyStore(temp_onto)


@pytest.fixture
def query(temp_onto, store):
    return QueryEngine(temp_onto, store)


@pytest.fixture
def axiom(temp_onto, store):
    return AxiomEngine(temp_onto, store)


@pytest.fixture
def sparql(temp_onto):
    return SparqlEngine(temp_onto)


@pytest.fixture
def export(temp_onto, store):
    return ExportEngine(temp_onto, store)


def test_core_workflow_end_to_end(store, query, axiom, sparql, export):
    """
    Full workflow:
    1. Create top-level hierarchy
    2. Create properties
    3. Add restrictions
    4. Add disjointness
    5. Run SPARQL to verify structure
    6. Export Turtle
    7. Verify exported content has proper skos:/dcterms: IRIs
    """

    # --- 1. Create hierarchy ---
    exposure_iri = store.create_class(
        label="Exposure",
        definition="Any environmental exposure variable",
        source="SpacEO",
    )
    assert exposure_iri is not None

    air_iri = store.create_class(
        label="AirQuality",
        definition="Variables related to air quality",
        parent_iri=exposure_iri,
    )
    water_iri = store.create_class(
        label="WaterQuality",
        definition="Variables related to water quality",
        parent_iri=exposure_iri,
    )
    pm25_iri = store.create_class(
        label="PM25",
        definition="Fine particulate matter with diameter <= 2.5 micrometers",
        parent_iri=air_iri,
        source="ACAG_V5",
        original_name="pm25_annual",
    )
    no2_iri = store.create_class(
        label="NO2",
        definition="Nitrogen dioxide concentration",
        parent_iri=air_iri,
        source="ACAG_V5",
    )

    # Filler classes for restrictions
    chemical_iri = store.create_class(
        label="Chemical",
        definition="A chemical substance",
    )
    unit_iri = store.create_class(
        label="MicrogramsPerCubicMeter",
        definition="Micrograms per cubic meter (ug/m3)",
    )

    # Verify hierarchy
    hierarchy = query.get_hierarchy(root_label="Exposure")
    assert len(hierarchy) == 1
    root = hierarchy[0]
    assert root["label"] == "Exposure"
    assert "children" in root
    child_labels = [c["label"] for c in root["children"]]
    assert "AirQuality" in child_labels

    # --- 2. Create properties ---
    has_agent_iri = store.create_property(
        label="hasAgent",
        domain_iri=exposure_iri,
        range_type="object",
        property_type="object",
    )
    assert has_agent_iri is not None

    has_unit_iri = store.create_property(
        label="hasUnit",
        domain_iri=exposure_iri,
        range_type="object",
        property_type="object",
    )
    assert has_unit_iri is not None

    # --- 3. Add restrictions ---
    ok = axiom.add_restriction(
        class_iri=pm25_iri,
        property_label="hasAgent",
        restriction_type="some",
        filler_iri_or_value=chemical_iri,
    )
    assert ok is True

    ok = axiom.add_restriction(
        class_iri=pm25_iri,
        property_label="hasUnit",
        restriction_type="some",
        filler_iri_or_value=unit_iri,
    )
    assert ok is True

    ok = axiom.add_restriction(
        class_iri=pm25_iri,
        property_label="hasUnit",
        restriction_type="exact",
        filler_iri_or_value=unit_iri,
        cardinality=1,
    )
    assert ok is True

    # --- 4. Add disjointness ---
    ok = axiom.add_disjoint([air_iri, water_iri])
    assert ok is True

    ok = axiom.add_disjoint([pm25_iri, no2_iri])
    assert ok is True

    # --- 5. Run SPARQL to verify ---
    # Query all classes
    results = sparql.query("""
        SELECT ?cls ?label WHERE {
            ?cls a owl:Class .
            ?cls rdfs:label ?label .
        }
    """)
    labels = [r["label"] for r in results]
    assert "PM25" in labels
    assert "AirQuality" in labels
    assert "Exposure" in labels

    # Query children of AirQuality
    results = sparql.query(f"""
        SELECT ?child ?label WHERE {{
            ?child rdfs:subClassOf <{air_iri}> .
            ?child rdfs:label ?label .
        }}
    """)
    child_labels = [r["label"] for r in results]
    assert "PM25" in child_labels
    assert "NO2" in child_labels

    # ASK for a specific class
    result = sparql.query("""
        ASK { ?cls rdfs:label "PM25" }
    """)
    assert result is True

    # --- 6. Export Turtle ---
    fd, ttl_path = tempfile.mkstemp(suffix=".ttl")
    os.close(fd)
    try:
        export.export_owl("turtle", ttl_path)

        with open(ttl_path) as f:
            turtle_content = f.read()

        # --- 7. Verify exported content ---
        # Check that standard vocabulary IRIs are used (remapped by ExportEngine)
        assert "skos:definition" in turtle_content or "http://www.w3.org/2004/02/skos/core#definition" in turtle_content
        assert "dcterms:source" in turtle_content or "http://purl.org/dc/terms/source" in turtle_content
        assert "dcterms:created" in turtle_content or "http://purl.org/dc/terms/created" in turtle_content

        # Check that our classes appear
        assert "PM25" in turtle_content
        assert "AirQuality" in turtle_content
        assert "Exposure" in turtle_content

        # Check that restrictions appear (OWL restriction vocabulary)
        assert "owl:Restriction" in turtle_content or "owl:someValuesFrom" in turtle_content or "someValuesFrom" in turtle_content

    finally:
        if os.path.exists(ttl_path):
            os.unlink(ttl_path)


def test_workflow_validation_after_build(store, query, axiom):
    """After building a hierarchy with restrictions, validation should pass."""
    exp_iri = store.create_class(label="Exposure", definition="Any exposure")
    store.create_class(label="AirExposure", definition="Air-related exposure", parent_iri=exp_iri)
    store.create_class(label="WaterExposure", definition="Water-related exposure", parent_iri=exp_iri)

    report = query.validate_ontology()
    # No errors expected; warnings for orphans are OK since we have a root
    assert report["errors"] == []


def test_workflow_stats_after_build(store, query, axiom):
    """Stats should reflect the built hierarchy."""
    exp_iri = store.create_class(label="Exposure", definition="Any exposure")
    store.create_class(label="AirExposure", definition="Air", parent_iri=exp_iri)
    store.create_class(label="WaterExposure", definition="Water", parent_iri=exp_iri)
    store.create_class(label="PM25", definition="PM2.5", parent_iri=store.onto["AirExposure"].iri)

    stats = query.get_stats()
    assert stats["class_count"] == 4
    assert stats["max_depth"] == 2  # Exposure -> AirExposure -> PM25


def test_sparql_with_restrictions(store, axiom, sparql):
    """SPARQL should be able to find restriction patterns in the ontology."""
    parent_iri = store.create_class(label="Variable", definition="A variable")
    filler_iri = store.create_class(label="Quality", definition="A quality")
    prop_iri = store.create_property(label="measuresQuality", domain_iri=parent_iri, range_type="object", property_type="object")
    child_iri = store.create_class(label="AirVar", definition="An air variable", parent_iri=parent_iri)

    axiom.add_restriction(
        class_iri=child_iri,
        property_label="measuresQuality",
        restriction_type="some",
        filler_iri_or_value=filler_iri,
    )

    # Query for restriction patterns
    results = sparql.query("""
        SELECT ?cls ?prop ?filler WHERE {
            ?cls rdfs:subClassOf ?restr .
            ?restr a owl:Restriction .
            ?restr owl:onProperty ?prop .
            ?restr owl:someValuesFrom ?filler .
        }
    """)
    assert len(results) >= 1
    # The restriction should reference our property and filler
    props = [r["prop"] for r in results]
    assert any("measuresQuality" in p for p in props)
```

### 8.2 — Run full test suite

```bash
cd ontology-builder-mcp && python -m pytest tests/ -v
```

Expected output:
- `tests/test_store.py` — all existing tests pass (12 tests)
- `tests/test_query.py` — all existing tests pass
- `tests/test_export.py` — all existing tests pass
- `tests/test_merge.py` — all existing tests pass
- `tests/test_xref.py` — all existing tests pass
- `tests/test_schemas.py` — all existing tests pass
- `tests/test_axiom.py` — 10 tests pass
- `tests/test_reasoner.py` — 1-3 tests pass (Java-dependent tests may skip)
- `tests/test_sparql.py` — 6 tests pass
- `tests/test_pattern.py` — 8 tests pass
- `tests/test_server.py` — all tests pass (existing + 4 new)
- `tests/test_core_workflow.py` — 4 tests pass

### 8.3 — Commit

```bash
cd ontology-builder-mcp && git add tests/test_core_workflow.py && git commit -m "test: add end-to-end integration test for core workflow

Exercises: hierarchy creation → properties → restrictions →
disjointness → SPARQL queries → Turtle export → content verification.
Validates skos:/dcterms: IRI remapping in exports."
```
