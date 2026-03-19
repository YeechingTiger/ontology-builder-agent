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
