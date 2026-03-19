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
