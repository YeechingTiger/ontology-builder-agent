# ontology-builder-mcp/tests/test_merge.py
import pytest
from engine.store import OntologyStore
from engine.merge import MergeEngine


@pytest.fixture
def store(temp_onto):
    s = OntologyStore(temp_onto)
    s.create_class(label="AirQuality", definition="Air quality domain")
    s.create_class(label="PM25", definition="Fine particulate matter <= 2.5 um", parent_iri=s.onto["AirQuality"].iri)
    s.create_class(label="FinePM", definition="Fine particulate matter", parent_iri=s.onto["AirQuality"].iri)
    return s


@pytest.fixture
def merge(store, temp_onto):
    return MergeEngine(temp_onto, store)


def test_propose_merge(merge, store):
    pm25_iri = store.onto["PM25"].iri
    finepm_iri = store.onto["FinePM"].iri
    preview = merge.propose_merge(pm25_iri, finepm_iri)
    assert preview is not None
    assert "merged_label" in preview
    assert "PM25" in preview["merged_label"] or "FinePM" in preview["merged_label"]


def test_execute_merge(merge, store):
    pm25_iri = store.onto["PM25"].iri
    finepm_iri = store.onto["FinePM"].iri
    merged_iri = merge.execute_merge(pm25_iri, finepm_iri, keep="a")
    assert merged_iri == pm25_iri
    assert store.get_class(iri=finepm_iri) is None


def test_import_batch(merge, store):
    variables = [
        {"label": "Ozone", "definition": "Ground-level ozone", "parent_label": "AirQuality", "source": "FAQSD"},
        {"label": "PM25", "definition": "Duplicate", "parent_label": "AirQuality", "source": "FAQSD"},
    ]
    result = merge.import_batch(variables)
    assert len(result["created"]) == 1
    assert result["created"][0]["label"] == "Ozone"
    assert len(result["skipped_duplicates"]) == 1


def test_diff_ontologies(merge, store, tmp_path):
    from engine.export import ExportEngine
    export = ExportEngine(store.onto, store)
    path_a = str(tmp_path / "onto_a.rdf")
    export.export_owl("rdfxml", path_a)
    store.create_class(label="Ozone", definition="Ground-level ozone", parent_iri=store.onto["AirQuality"].iri)
    path_b = str(tmp_path / "onto_b.rdf")
    export.export_owl("rdfxml", path_b)
    diff = merge.diff_ontologies(path_a, path_b)
    assert "Ozone" in diff["added"]
    assert len(diff["removed"]) == 0
