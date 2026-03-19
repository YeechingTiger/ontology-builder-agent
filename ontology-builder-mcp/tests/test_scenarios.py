"""
Scenario-based tests for the Core Ontologist Agent.

These test realistic ontology engineering workflows — not individual tools,
but how an ontologist would actually use the agent end-to-end.

Scenarios:
  1. Build a mini-ontology from scratch (scope → capture → model → integrate → evaluate → release)
  2. Design pattern application (measurement, value partition, spatial-temporal)
  3. Competency question testing via SPARQL
  4. Cross-study harmonization (two sources, overlapping concepts)
  5. Extension workflow (add source to existing ontology)
  6. Error recovery (contradictions, invalid inputs, namespace hygiene)
  7. Hierarchy restructuring (flat → grouped)
"""
import os
import json
import tempfile
import pytest
from owlready2 import Thing, AllDisjoint

from engine.store import OntologyStore
from engine.query import QueryEngine
from engine.axiom import AxiomEngine
from engine.sparql import SparqlEngine
from engine.pattern import PatternEngine
from engine.export import ExportEngine
from engine.merge import MergeEngine


# ============================================================
# Fixtures
# ============================================================

@pytest.fixture
def engines(temp_onto):
    """Create all engine instances for a fresh ontology."""
    store = OntologyStore(temp_onto)
    query = QueryEngine(temp_onto, store)
    axiom = AxiomEngine(temp_onto, store)
    sparql = SparqlEngine(temp_onto)
    pattern = PatternEngine(temp_onto, store, axiom)
    export = ExportEngine(temp_onto, store)
    merge = MergeEngine(temp_onto, store)
    return {
        "onto": temp_onto,
        "store": store,
        "query": query,
        "axiom": axiom,
        "sparql": sparql,
        "pattern": pattern,
        "export": export,
        "merge": merge,
    }


# ============================================================
# Scenario 1: Build a Mini-Ontology from Scratch
# Simulates the full 6-phase workflow
# ============================================================

class TestScenario1_BuildFromScratch:
    """
    An ontologist builds a small air quality ontology:
    - 3 pollutant variables (PM2.5, NO2, Ozone)
    - 2 object properties (measuresQuality, hasUnit)
    - External cross-reference placeholder
    - Disjointness between pollutants
    - Export to Turtle with proper namespaces
    """

    def test_full_workflow(self, engines):
        store, axiom, query, sparql, export = (
            engines["store"], engines["axiom"], engines["query"],
            engines["sparql"], engines["export"],
        )

        # --- Phase 1: Scope (create upper hierarchy) ---
        env_iri = store.create_class(
            label="EnvironmentalVariable",
            definition="A variable measuring an environmental exposure",
        )
        aq_iri = store.create_class(
            label="AirQualityVariable",
            definition="A variable measuring ambient air quality",
            parent_iri=env_iri,
        )
        assert env_iri is not None
        assert aq_iri is not None

        # --- Phase 2: Capture (add 3 pollutant concepts) ---
        pm25_iri = store.create_class(
            label="PM25", definition="Fine particulate matter with aerodynamic diameter <= 2.5 micrometers",
            parent_iri=aq_iri, source="ACAG_V5", original_name="pm25_annual",
            annotations={"spaceo_confidence": "0.95", "spaceo_approvalMethod": "automatic"},
        )
        no2_iri = store.create_class(
            label="NO2", definition="Nitrogen dioxide concentration in ambient air",
            parent_iri=aq_iri, source="EPA_AQS", original_name="no2_daily_max",
        )
        o3_iri = store.create_class(
            label="Ozone", definition="Ground-level ozone concentration",
            parent_iri=aq_iri, source="EPA_AQS", original_name="ozone_8hr_max",
        )
        assert pm25_iri and no2_iri and o3_iri

        # --- Phase 3: Model (properties + restrictions + disjointness) ---

        # Create object properties
        quality_prop = store.create_property(
            label="measuresQuality", domain_iri=env_iri,
            range_type="object", property_type="object",
        )
        unit_prop = store.create_property(
            label="hasUnit", domain_iri=env_iri,
            range_type="object", property_type="object",
        )

        # Create filler classes for restrictions
        air_quality = store.create_class(label="AirQuality", definition="The quality of ambient air")
        microgram = store.create_class(label="MicrogramPerCubicMeter", definition="ug/m3")
        ppb = store.create_class(label="PartsPerBillion", definition="ppb")

        # Add restrictions: PM2.5 measuresQuality some AirQuality
        assert axiom.add_restriction(pm25_iri, "measuresQuality", "some", air_quality)
        assert axiom.add_restriction(pm25_iri, "hasUnit", "some", microgram)
        assert axiom.add_restriction(no2_iri, "measuresQuality", "some", air_quality)
        assert axiom.add_restriction(no2_iri, "hasUnit", "some", ppb)
        assert axiom.add_restriction(o3_iri, "measuresQuality", "some", air_quality)
        assert axiom.add_restriction(o3_iri, "hasUnit", "some", ppb)

        # Declare pollutants disjoint
        assert axiom.add_disjoint([pm25_iri, no2_iri, o3_iri])

        # --- Phase 4: Integrate (check for duplicates) ---
        similar = query.find_similar(label="PM2.5", definition="particulate matter", threshold=0.2)
        assert len(similar) >= 1  # Should find PM25

        # --- Phase 5: Evaluate ---

        # Structural validation
        report = query.validate_ontology()
        assert report["errors"] == []

        # Stats
        stats = query.get_stats()
        assert stats["class_count"] >= 8  # env, aq, pm25, no2, o3, air_quality, ug, ppb
        assert stats["max_depth"] >= 2

        # SPARQL: "What variables measure air quality?"
        results = sparql.query(f"""
            SELECT ?var ?label WHERE {{
                ?var rdfs:subClassOf <{aq_iri}> .
                ?var rdfs:label ?label .
            }}
        """)
        labels = [r["label"] for r in results]
        assert "PM25" in labels
        assert "NO2" in labels
        assert "Ozone" in labels

        # SPARQL: ASK if PM25 exists
        assert sparql.query('ASK { ?x rdfs:label "PM25" }') is True

        # --- Phase 6: Release (export) ---
        with tempfile.NamedTemporaryFile(suffix=".ttl", delete=False) as f:
            ttl_path = f.name
        try:
            export.export_owl("turtle", ttl_path)
            content = open(ttl_path).read()

            # Verify standard namespace IRIs
            assert "skos:definition" in content or "http://www.w3.org/2004/02/skos/core#definition" in content
            assert "dcterms:source" in content or "http://purl.org/dc/terms/source" in content
            assert "dcterms:created" in content or "http://purl.org/dc/terms/created" in content

            # Verify ontology metadata
            assert "owl:versionInfo" in content
            assert "dcterms:title" in content

            # Verify class content
            assert "PM25" in content
            assert "NO2" in content
            assert "Ozone" in content
            assert "AirQualityVariable" in content

            # Verify OWL restrictions appear
            assert "owl:someValuesFrom" in content or "owl:Restriction" in content
        finally:
            os.unlink(ttl_path)


# ============================================================
# Scenario 2: Design Pattern Application
# ============================================================

class TestScenario2_DesignPatterns:
    """
    Use the pattern engine to create structured OWL entities:
    - Measurement pattern (variable + quality + unit)
    - Value partition (closed enum of spatial resolutions)
    """

    def test_value_partition_creates_closed_enum(self, engines):
        """Create a SpatialResolution enum with 4 values."""
        store, pattern = engines["store"], engines["pattern"]

        result = pattern.create_value_partition(
            class_label="SpatialResolution",
            values=["CensusTract", "County", "Grid1km", "Grid4km"],
        )

        assert result is not None
        assert "class_iri" in result
        assert len(result["individual_iris"]) == 4

        # Verify each individual exists
        for label in ["CensusTract", "County", "Grid1km", "Grid4km"]:
            cls = store.onto[label]
            assert cls is not None

    def test_measurement_pattern_creates_restrictions(self, engines):
        """Apply the measurement pattern to create a variable with quality + unit restrictions."""
        store, axiom, pattern = engines["store"], engines["axiom"], engines["pattern"]

        # Pre-create required classes and properties
        var_parent = store.create_class(label="Variable", definition="A measured variable")
        quality_cls = store.create_class(label="Temperature", definition="Ambient temperature")
        unit_cls = store.create_class(label="DegreeCelsius", definition="Celsius")
        store.create_property(label="measuresQuality", domain_iri=var_parent, range_type="object", property_type="object")
        store.create_property(label="hasUnit", domain_iri=var_parent, range_type="object", property_type="object")

        result = pattern.apply_pattern("measurement", {
            "variable": "Tmax",
            "quality": quality_cls,
            "unit": unit_cls,
            "parent": var_parent,
        })

        assert result is not None
        assert len(result) >= 1

        # Verify Tmax class exists with restrictions
        tmax = store.onto["Tmax"]
        assert tmax is not None
        restrictions = [a for a in tmax.is_a if not isinstance(a, type)]
        assert len(restrictions) >= 1  # At least one someValuesFrom restriction

    def test_list_available_patterns(self, engines):
        """Verify all 4 patterns are available."""
        patterns = engines["pattern"].list_patterns()
        assert "measurement" in patterns
        assert "value-partition" in patterns
        assert "spatial-temporal" in patterns
        assert "provenance" in patterns


# ============================================================
# Scenario 3: Competency Question Testing via SPARQL
# ============================================================

class TestScenario3_CompetencyQuestions:
    """
    Define competency questions, build an ontology to answer them,
    then verify each CQ passes via SPARQL.

    CQ1: "What variables are from the PRISM dataset?"
    CQ2: "What are the children of ClimateVariable?"
    CQ3: "Does a class called Precipitation exist?"
    CQ4: "How many classes are in the ontology?"
    """

    def _build_climate_ontology(self, store):
        """Build a small climate ontology for CQ testing."""
        root = store.create_class(label="Variable", definition="Any variable")
        climate = store.create_class(label="ClimateVariable", definition="Climate variables", parent_iri=root)
        store.create_class(label="Precipitation", definition="Rainfall measurement",
                           parent_iri=climate, source="PRISM")
        store.create_class(label="Temperature", definition="Air temperature",
                           parent_iri=climate, source="PRISM")
        store.create_class(label="Humidity", definition="Relative humidity",
                           parent_iri=climate, source="PRISM")
        store.create_class(label="WindSpeed", definition="Wind speed at 10m",
                           parent_iri=climate, source="ERA5")
        return climate

    def test_cq1_variables_from_prism(self, engines):
        """CQ1: What variables are from the PRISM dataset?"""
        self._build_climate_ontology(engines["store"])

        results = engines["sparql"].query("""
            SELECT ?var ?label WHERE {
                ?var a owl:Class .
                ?var rdfs:label ?label .
                ?var spaceo:dcterms_source "PRISM" .
            }
        """)
        labels = [r["label"] for r in results]
        assert "Precipitation" in labels
        assert "Temperature" in labels
        assert "Humidity" in labels
        assert "WindSpeed" not in labels  # ERA5, not PRISM

    def test_cq2_children_of_climate(self, engines):
        """CQ2: What are the children of ClimateVariable?"""
        climate = self._build_climate_ontology(engines["store"])

        results = engines["sparql"].query(f"""
            SELECT ?child ?label WHERE {{
                ?child rdfs:subClassOf <{climate}> .
                ?child rdfs:label ?label .
            }}
        """)
        labels = [r["label"] for r in results]
        assert len(labels) == 4
        assert "Precipitation" in labels
        assert "WindSpeed" in labels

    def test_cq3_precipitation_exists(self, engines):
        """CQ3: Does a class called Precipitation exist?"""
        self._build_climate_ontology(engines["store"])

        result = engines["sparql"].query("""
            ASK { ?x rdfs:label "Precipitation" }
        """)
        assert result is True

    def test_cq4_class_count(self, engines):
        """CQ4: How many classes are in the ontology?"""
        self._build_climate_ontology(engines["store"])

        results = engines["sparql"].query("""
            SELECT (COUNT(?cls) AS ?count) WHERE {
                ?cls a owl:Class .
                ?cls rdfs:label ?label .
            }
        """)
        # Should have at least 6 classes (Variable, ClimateVariable, 4 leaf vars)
        count = int(results[0]["count"])
        assert count >= 6


# ============================================================
# Scenario 4: Cross-Study Harmonization
# ============================================================

class TestScenario4_CrossStudyHarmonization:
    """
    Two sources (Source_A, Source_B) have overlapping temperature concepts.
    The agent should detect similarity and allow merging or mapping.
    """

    def test_detect_similar_variables_across_sources(self, engines):
        """Variables from different sources with similar names/definitions should be detected."""
        store, query = engines["store"], engines["query"]

        root = store.create_class(label="Variable", definition="Any variable")

        # Source A: "MaxTemperature"
        store.create_class(
            label="MaxTemperature", definition="Daily maximum air temperature at 2 meters",
            parent_iri=root, source="Source_A",
        )

        # Source B: "Tmax" with similar definition
        store.create_class(
            label="Tmax", definition="Maximum air temperature",
            parent_iri=root, source="Source_B",
        )

        # find_similar should detect the overlap
        similar = query.find_similar(
            label="maximum temperature",
            definition="daily maximum air temperature",
            threshold=0.2,
        )
        labels = [r["label"] for r in similar]
        assert "MaxTemperature" in labels or "Tmax" in labels

    def test_merge_duplicate_concepts(self, engines):
        """Merge two near-duplicate concepts, keeping the richer one."""
        store, merge = engines["store"], engines["merge"]

        root = store.create_class(label="Variable", definition="Any variable")
        a_iri = store.create_class(
            label="DailyMaxTemp", definition="Daily maximum temperature",
            parent_iri=root, source="Source_A",
        )
        b_iri = store.create_class(
            label="Tmax", definition="Max temperature",
            parent_iri=root, source="Source_B",
        )

        # Preview merge
        preview = merge.propose_merge(a_iri, b_iri)
        assert preview is not None
        assert "merged_label" in preview

        # Execute merge (keep A which has richer definition)
        merged = merge.execute_merge(a_iri, b_iri, keep="a")
        assert merged == a_iri

        # Verify B is gone, A survives with B's label as altLabel
        assert store.get_class(iri=b_iri) is None
        a_data = store.get_class(iri=a_iri)
        assert a_data is not None
        assert "Tmax" in a_data["annotations"].get("skos:altLabel", [])

    def test_batch_import_detects_duplicates(self, engines):
        """Batch import should skip variables that already exist."""
        store, merge = engines["store"], engines["merge"]

        root = store.create_class(label="Variable", definition="Any variable")
        store.create_class(label="PM25", definition="Fine particulate matter", parent_iri=root)

        result = merge.import_batch([
            {"label": "PM25", "definition": "Duplicate!", "parent_label": "Variable"},
            {"label": "NO2", "definition": "Nitrogen dioxide", "parent_label": "Variable"},
            {"label": "Ozone", "definition": "Ground-level ozone", "parent_label": "Variable"},
        ])

        assert len(result["created"]) == 2  # NO2, Ozone
        assert len(result["skipped_duplicates"]) == 1  # PM25
        assert result["skipped_duplicates"][0]["label"] == "PM25"


# ============================================================
# Scenario 5: Extension Workflow
# ============================================================

class TestScenario5_ExtensionWorkflow:
    """
    Start with an existing ontology (Source A), extend it with Source B,
    then verify diff shows the additions without breaking existing classes.
    """

    def test_extend_without_breaking_existing(self, engines):
        store, query, export, merge = (
            engines["store"], engines["query"], engines["export"], engines["merge"],
        )

        # Build base ontology (Source A: food access)
        social = store.create_class(label="SocialVariable", definition="Social variables")
        food = store.create_class(label="FoodAccess", definition="Food access", parent_iri=social, source="FARA")
        store.create_class(label="LowAccessPop", definition="Low access population", parent_iri=food, source="FARA")
        store.create_class(label="PovertyRate", definition="Poverty rate", parent_iri=food, source="FARA")

        # Save snapshot A
        with tempfile.NamedTemporaryFile(suffix=".rdf", delete=False) as f:
            path_a = f.name
        export.export_owl("rdfxml", path_a)

        base_count = query.get_stats()["class_count"]

        # Extend with Source B (climate)
        natural = store.create_class(label="NaturalVariable", definition="Natural environment variables")
        climate = store.create_class(label="Climate", definition="Climate", parent_iri=natural, source="PRISM")
        store.create_class(label="Precipitation", definition="Rainfall", parent_iri=climate, source="PRISM")
        store.create_class(label="Temperature", definition="Air temp", parent_iri=climate, source="PRISM")

        # Save snapshot B
        with tempfile.NamedTemporaryFile(suffix=".rdf", delete=False) as f:
            path_b = f.name
        export.export_owl("rdfxml", path_b)

        try:
            # Diff
            diff = merge.diff_ontologies(path_a, path_b)
            assert len(diff["added"]) == 4  # NaturalVariable, Climate, Precipitation, Temperature
            assert len(diff["removed"]) == 0
            assert "FoodAccess" in diff["unchanged"]
            assert "LowAccessPop" in diff["unchanged"]

            # Existing classes still intact
            new_count = query.get_stats()["class_count"]
            assert new_count == base_count + 4

            # Hierarchy has both branches
            tree = query.get_hierarchy()
            top_labels = [n["label"] for n in tree]
            assert "SocialVariable" in top_labels
            assert "NaturalVariable" in top_labels

            # Validation still passes
            report = query.validate_ontology()
            assert report["errors"] == []
        finally:
            os.unlink(path_a)
            os.unlink(path_b)


# ============================================================
# Scenario 6: Error Recovery
# ============================================================

class TestScenario6_ErrorRecovery:
    """
    Test graceful handling of invalid inputs, contradictions,
    and namespace issues.
    """

    def test_restriction_on_nonexistent_class_is_graceful(self, engines):
        """Adding a restriction to a nonexistent class returns False, not an exception."""
        result = engines["axiom"].add_restriction(
            class_iri="http://spacescans.org/ontology/spaceo#DoesNotExist",
            property_label="someProperty",
            restriction_type="some",
            filler_iri_or_value="http://spacescans.org/ontology/spaceo#AlsoDoesNotExist",
        )
        assert result is False

    def test_disjoint_with_missing_class_is_graceful(self, engines):
        """Disjointness with a missing class returns False."""
        store = engines["store"]
        real = store.create_class(label="RealClass", definition="Exists")
        result = engines["axiom"].add_disjoint([real, "http://spacescans.org/ontology/spaceo#Fake"])
        assert result is False

    def test_duplicate_class_creation_returns_none(self, engines):
        """Creating a class with the same label twice returns None."""
        store = engines["store"]
        first = store.create_class(label="UniqueClass", definition="First")
        second = store.create_class(label="UniqueClass", definition="Second attempt")
        assert first is not None
        assert second is None

    def test_sparql_on_empty_ontology_returns_empty(self, engines):
        """SPARQL query on empty ontology returns empty results."""
        results = engines["sparql"].query("""
            SELECT ?x WHERE { ?x rdfs:label "Nothing" }
        """)
        assert results == []

    def test_export_preserves_namespace_hygiene(self, engines):
        """Exported Turtle must use standard vocabulary IRIs, not local surrogates."""
        store, export = engines["store"], engines["export"]

        store.create_class(label="TestVar", definition="A test variable", source="TestSource")

        with tempfile.NamedTemporaryFile(suffix=".ttl", delete=False) as f:
            path = f.name
        try:
            export.export_owl("turtle", path)
            content = open(path).read()

            # Must have standard prefix declarations
            assert "@prefix skos:" in content
            assert "@prefix dcterms:" in content
            assert "@prefix spaceo:" in content

            # Must NOT have local surrogates as the primary annotation predicates
            # (they may appear as declarations but shouldn't be used on classes)
            lines_with_skos_def = [l for l in content.split("\n")
                                   if "skos:definition" in l or "skos_definition" in l]
            # At least one line should use the proper skos: prefix
            assert any("skos:definition" in l for l in lines_with_skos_def)
        finally:
            os.unlink(path)

    def test_find_similar_returns_scored_results(self, engines):
        """Similarity search returns results with scores for ranking."""
        store, query = engines["store"], engines["query"]

        store.create_class(label="FinePM", definition="Fine particulate matter less than 2.5 um")
        store.create_class(label="CoarsePM", definition="Coarse particulate matter between 2.5 and 10 um")

        results = query.find_similar(
            label="particulate matter",
            definition="fine particles in air",
            threshold=0.15,
        )
        assert len(results) >= 1
        # Results should be sorted by score descending
        scores = [r["score"] for r in results]
        assert scores == sorted(scores, reverse=True)


# ============================================================
# Scenario 7: Hierarchy Restructuring
# ============================================================

class TestScenario7_HierarchyRestructuring:
    """
    Start with a flat hierarchy (many children under one parent),
    then restructure by adding intermediate grouping classes.
    """

    def test_restructure_flat_to_grouped(self, engines):
        """Move children from a flat parent into grouped sub-parents."""
        store, query = engines["store"], engines["query"]

        # Create flat hierarchy: Variable > {Tmax, Tmin, Ppt, Humidity, PM25, NO2}
        root = store.create_class(label="Variable", definition="Any variable")
        tmax = store.create_class(label="Tmax", definition="Max temperature", parent_iri=root)
        tmin = store.create_class(label="Tmin", definition="Min temperature", parent_iri=root)
        ppt = store.create_class(label="Ppt", definition="Precipitation", parent_iri=root)
        hum = store.create_class(label="Humidity", definition="Relative humidity", parent_iri=root)
        pm25 = store.create_class(label="PM25", definition="Fine particulate matter", parent_iri=root)
        no2 = store.create_class(label="NO2", definition="Nitrogen dioxide", parent_iri=root)

        # Verify it's flat: 6 direct children
        children = query.get_children(label="Variable")
        assert len(children) == 6

        # Restructure: create intermediate groups
        climate = store.create_class(label="ClimateVar", definition="Climate variables", parent_iri=root)
        airq = store.create_class(label="AirQualityVar", definition="Air quality variables", parent_iri=root)

        # Move climate vars under ClimateVar
        store.update_class(tmax, fields_to_update={"parent_iri": climate})
        store.update_class(tmin, fields_to_update={"parent_iri": climate})
        store.update_class(ppt, fields_to_update={"parent_iri": climate})
        store.update_class(hum, fields_to_update={"parent_iri": climate})

        # Move air quality vars under AirQualityVar
        store.update_class(pm25, fields_to_update={"parent_iri": airq})
        store.update_class(no2, fields_to_update={"parent_iri": airq})

        # Verify restructured: root now has 2 children (groups), each with 2-4 children
        root_children = query.get_children(label="Variable")
        root_labels = [c["label"] for c in root_children]
        assert "ClimateVar" in root_labels
        assert "AirQualityVar" in root_labels
        assert len(root_labels) == 2  # Only the groups, not the leaf vars

        climate_children = query.get_children(label="ClimateVar")
        assert len(climate_children) == 4

        airq_children = query.get_children(label="AirQualityVar")
        assert len(airq_children) == 2

    def test_ancestors_after_restructuring(self, engines):
        """After moving a class, its ancestor chain should reflect the new location."""
        store, query = engines["store"], engines["query"]

        root = store.create_class(label="Root", definition="Root")
        group = store.create_class(label="Group", definition="Intermediate", parent_iri=root)
        leaf_iri = store.create_class(label="Leaf", definition="A leaf", parent_iri=root)

        # Move leaf under group
        store.update_class(leaf_iri, fields_to_update={"parent_iri": group})

        ancestors = query.get_ancestors(label="Leaf")
        ancestor_labels = [a["label"] for a in ancestors]
        assert "Group" in ancestor_labels
        assert "Root" in ancestor_labels
