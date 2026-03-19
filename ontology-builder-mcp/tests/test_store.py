# ontology-builder-mcp/tests/test_store.py
import pytest
from engine.store import OntologyStore


@pytest.fixture
def store(temp_onto):
    return OntologyStore(temp_onto)


def test_create_class_basic(store):
    iri = store.create_class(
        label="PM25",
        definition="Fine particulate matter with diameter <= 2.5 micrometers",
    )
    assert iri is not None
    assert "PM25" in iri


def test_create_class_with_parent(store):
    parent_iri = store.create_class(label="AirQuality", definition="Air quality variables")
    child_iri = store.create_class(
        label="PM25",
        definition="Fine particulate matter",
        parent_iri=parent_iri,
    )
    cls = store.get_class(child_iri)
    assert cls is not None
    assert cls["parent_iri"] == parent_iri


def test_create_class_with_annotations(store):
    iri = store.create_class(
        label="PM25",
        definition="Fine particulate matter",
        source="ACAG_V5",
        original_name="PM25",
        annotations={"spaceo_confidence": "0.95"},
    )
    cls = store.get_class(iri)
    assert cls["annotations"]["dcterms:source"] == "ACAG_V5"
    assert cls["annotations"]["spaceo:originalName"] == "PM25"
    assert "dcterms:created" in cls["annotations"]


def test_add_equivalence(store):
    iri = store.create_class(label="PM25", definition="Fine particulate matter")
    store.add_equivalence(iri, "http://purl.obolibrary.org/obo/CHEBI_53243")
    cls = store.get_class(iri)
    assert "owl:equivalentClass" in cls["annotations"]


def test_add_see_also(store):
    iri = store.create_class(label="PM25", definition="Fine particulate matter")
    store.add_see_also(iri, "http://purl.obolibrary.org/obo/ENVO_01000744")
    assert store.get_class(iri) is not None


def test_create_class_duplicate_label_returns_error(store):
    store.create_class(label="PM25", definition="First")
    result = store.create_class(label="PM25", definition="Second")
    assert result is None


def test_get_class_by_label(store):
    iri = store.create_class(label="PM25", definition="Fine particulate matter")
    cls = store.get_class(label="PM25")
    assert cls is not None
    assert cls["iri"] == iri


def test_get_class_not_found(store):
    result = store.get_class(label="NonExistent")
    assert result is None


def test_update_class(store):
    iri = store.create_class(label="PM25", definition="Old definition")
    store.update_class(iri, fields_to_update={"definition": "Updated definition"})
    cls = store.get_class(iri)
    assert cls["definition"] == "Updated definition"


def test_remove_class(store):
    iri = store.create_class(label="PM25", definition="Fine particulate matter")
    removed = store.remove_class(iri)
    assert iri in removed
    assert store.get_class(iri) is None


def test_create_property(store):
    class_iri = store.create_class(label="PM25", definition="Fine particulate matter")
    prop_iri = store.create_property(
        label="hasUnit",
        domain_iri=class_iri,
        range_type="string",
        property_type="data",
    )
    assert prop_iri is not None


def test_add_annotation(store):
    iri = store.create_class(label="PM25", definition="Fine particulate matter")
    store.add_annotation(iri, "skos:altLabel", "Particulate Matter 2.5")
    cls = store.get_class(iri)
    assert "Particulate Matter 2.5" in cls["annotations"].get("skos:altLabel", [])
