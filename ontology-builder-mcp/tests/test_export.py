# ontology-builder-mcp/tests/test_export.py
import os
import tempfile
import pytest
from engine.store import OntologyStore
from engine.export import ExportEngine


@pytest.fixture
def store_with_data(temp_onto):
    store = OntologyStore(temp_onto)
    env_iri = store.create_class(label="NaturalEnvironment", definition="Natural environment")
    aq_iri = store.create_class(label="AirQuality", definition="Air quality", parent_iri=env_iri)
    store.create_class(
        label="PM25",
        definition="Fine particulate matter",
        parent_iri=aq_iri,
        source="ACAG_V5",
        original_name="PM25",
    )
    return store


@pytest.fixture
def export_engine(store_with_data, temp_onto):
    return ExportEngine(temp_onto, store_with_data)


def test_export_turtle(export_engine):
    with tempfile.NamedTemporaryFile(suffix=".ttl", delete=False) as f:
        path = f.name
    try:
        result = export_engine.export_owl("turtle", path)
        assert os.path.exists(result)
        content = open(result).read()
        assert "PM25" in content
    finally:
        os.unlink(path)


def test_export_rdfxml(export_engine):
    with tempfile.NamedTemporaryFile(suffix=".rdf", delete=False) as f:
        path = f.name
    try:
        result = export_engine.export_owl("rdfxml", path)
        assert os.path.exists(result)
        content = open(result).read()
        assert "PM25" in content
    finally:
        os.unlink(path)


def test_export_catalog_markdown(export_engine):
    with tempfile.NamedTemporaryFile(suffix=".md", delete=False) as f:
        path = f.name
    try:
        result = export_engine.export_catalog("markdown", path)
        assert os.path.exists(result)
        content = open(result).read()
        assert "PM25" in content
        assert "Fine particulate matter" in content
    finally:
        os.unlink(path)


def test_export_catalog_yaml(export_engine):
    import yaml
    with tempfile.NamedTemporaryFile(suffix=".yaml", delete=False) as f:
        path = f.name
    try:
        result = export_engine.export_catalog("yaml", path)
        assert os.path.exists(result)
        data = yaml.safe_load(open(result).read())
        assert len(data) >= 1
    finally:
        os.unlink(path)


def test_export_catalog_json(export_engine):
    import json
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
        path = f.name
    try:
        result = export_engine.export_catalog("json", path)
        data = json.loads(open(result).read())
        assert len(data) >= 1
        labels = [v["label"] for v in data]
        assert "PM25" in labels
    finally:
        os.unlink(path)
