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
