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
