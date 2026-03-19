import pytest
import json
from unittest.mock import AsyncMock, patch, MagicMock
from engine.xref import XrefEngine


@pytest.fixture
def xref(tmp_path):
    return XrefEngine(
        bioportal_api_key="test_key",
        bioportal_base_url="https://data.bioontology.org",
        ols_base_url="https://www.ebi.ac.uk/ols4/api",
        cache_ttl_days=7,
        cache_db_path=str(tmp_path / "test_cache.sqlite3"),
    )


def _mock_bioportal_response():
    return {
        "collection": [
            {
                "@id": "http://purl.obolibrary.org/obo/ENVO_01000744",
                "prefLabel": "precipitation",
                "definition": ["Water falling from clouds"],
                "links": {"ontology": "https://data.bioontology.org/ontologies/ENVO"},
            }
        ]
    }


def _mock_ols_response():
    return {
        "_embedded": {
            "terms": [
                {
                    "iri": "http://purl.obolibrary.org/obo/ENVO_01000744",
                    "label": "precipitation",
                    "description": ["Water falling from clouds"],
                    "ontology_name": "envo",
                }
            ]
        }
    }


def test_parse_bioportal_results(xref):
    raw = _mock_bioportal_response()
    results = xref._parse_bioportal_results(raw)
    assert len(results) == 1
    assert results[0]["label"] == "precipitation"
    assert "ENVO" in results[0]["iri"]


def test_parse_ols_results(xref):
    raw = _mock_ols_response()
    results = xref._parse_ols_results(raw)
    assert len(results) == 1
    assert results[0]["label"] == "precipitation"


def test_cache_stores_and_retrieves(xref):
    key = "bioportal:precipitation:ENVO"
    data = [{"iri": "test:123", "label": "precipitation", "definition": "test", "source_ontology": "ENVO"}]
    xref._cache_put(key, data)
    cached = xref._cache_get(key)
    assert cached is not None
    assert cached[0]["label"] == "precipitation"


def test_cache_miss_returns_none(xref):
    assert xref._cache_get("nonexistent_key") is None


def test_prefetch_batches_labels(xref):
    with patch.object(xref, "_fetch_bioportal", return_value=[]) as mock_fetch:
        xref.prefetch(labels=["PM25", "temperature", "precipitation"], ontologies=["ENVO"])
        assert mock_fetch.call_count == 3


@patch("time.sleep")
def test_bioportal_retry_on_429(mock_sleep, xref):
    mock_response_429 = MagicMock()
    mock_response_429.status_code = 429
    mock_response_200 = MagicMock()
    mock_response_200.status_code = 200
    mock_response_200.json.return_value = {"collection": []}
    with patch("httpx.get", side_effect=[mock_response_429, mock_response_200]) as mock_get:
        results = xref._fetch_bioportal("test_query")
        assert mock_get.call_count == 2
        assert results == []


@patch("time.sleep")
def test_bioportal_gives_up_after_3_retries(mock_sleep, xref):
    mock_responses = [MagicMock(status_code=500) for _ in range(3)]
    with patch("httpx.get", side_effect=mock_responses) as mock_get:
        results = xref._fetch_bioportal("test_query")
        assert results == []
        assert mock_get.call_count == 3
