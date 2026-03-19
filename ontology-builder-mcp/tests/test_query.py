# ontology-builder-mcp/tests/test_query.py
import pytest
from engine.store import OntologyStore
from engine.query import QueryEngine


@pytest.fixture
def populated_store(temp_onto):
    """Store pre-loaded with a small test hierarchy."""
    store = OntologyStore(temp_onto)
    env_iri = store.create_class(label="NaturalEnvironment", definition="Natural environment exposures")
    aq_iri = store.create_class(label="AirQuality", definition="Air quality variables", parent_iri=env_iri)
    store.create_class(label="PM25", definition="Fine particulate matter <= 2.5 um", parent_iri=aq_iri)
    store.create_class(label="PM10", definition="Particulate matter <= 10 um", parent_iri=aq_iri)
    store.create_class(label="Temperature", definition="Ambient temperature", parent_iri=env_iri)
    return store


@pytest.fixture
def query(populated_store, temp_onto):
    return QueryEngine(temp_onto, populated_store)


def test_search_exact(query):
    results = query.search_classes("PM25", match_type="exact")
    assert len(results) == 1
    assert results[0]["label"] == "PM25"


def test_search_fuzzy(query):
    results = query.search_classes("particulate matter", match_type="fuzzy")
    assert len(results) >= 1
    labels = [r["label"] for r in results]
    assert "PM25" in labels or "PM10" in labels


def test_search_no_results(query):
    results = query.search_classes("nonexistent_xyz", match_type="exact")
    assert len(results) == 0


def test_get_hierarchy(query):
    tree = query.get_hierarchy()
    assert tree is not None
    top_labels = [n["label"] for n in tree]
    assert "NaturalEnvironment" in top_labels


def test_get_hierarchy_from_root(query):
    tree = query.get_hierarchy(root_label="AirQuality")
    assert tree is not None
    assert tree[0]["label"] == "AirQuality"
    child_labels = [c["label"] for c in tree[0].get("children", [])]
    assert "PM25" in child_labels
    assert "PM10" in child_labels


def test_get_children(query):
    children = query.get_children(label="AirQuality")
    labels = [c["label"] for c in children]
    assert "PM25" in labels
    assert "PM10" in labels


def test_get_ancestors(query):
    ancestors = query.get_ancestors(label="PM25")
    labels = [a["label"] for a in ancestors]
    assert "AirQuality" in labels
    assert "NaturalEnvironment" in labels


def test_find_similar(query):
    results = query.find_similar(label="fine particulate", definition="particulate matter small diameter", threshold=0.3)
    assert len(results) >= 1
    labels = [r["label"] for r in results]
    assert "PM25" in labels or "PM10" in labels


def test_find_similar_below_threshold(query):
    results = query.find_similar(label="rainfall", definition="water from sky", threshold=0.9)
    assert len(results) == 0


def test_list_properties(query, populated_store):
    iri = populated_store.onto["PM25"].iri
    populated_store.create_property("hasUnit", iri, "string", "data")
    props = query.list_properties(label="PM25")
    assert len(props) >= 1


def test_validate_ontology(query):
    report = query.validate_ontology()
    assert "errors" in report
    assert "warnings" in report
    assert report["errors"] == []


def test_get_stats(query):
    stats = query.get_stats()
    assert stats["class_count"] == 5
    assert stats["max_depth"] >= 2
