"""Tests for cross-reference match evaluation — prevents blind first-result acceptance."""
import pytest
from engine.xref import XrefEngine


@pytest.fixture
def xref(tmp_path):
    return XrefEngine(
        bioportal_api_key="test",
        cache_db_path=str(tmp_path / "test_cache.sqlite3"),
    )


class TestEvaluateMatch:
    """Verify that match quality scoring prevents bad cross-references."""

    def test_exact_match_scores_high(self, xref):
        """Identical label and similar definition → high score."""
        result = xref.evaluate_match(
            query_label="precipitation",
            query_definition="total precipitation including rain and melted snow",
            candidate={"label": "precipitation", "definition": "Water falling from clouds as rain, snow, or hail", "iri": "ENVO:123", "source_ontology": "ENVO"},
        )
        assert result["match_type"] in ("exact", "strong")
        assert result["combined_score"] >= 0.4

    def test_overly_broad_match_is_penalized(self, xref):
        """'vapor pressure deficit' should NOT match generic 'pressure'."""
        result = xref.evaluate_match(
            query_label="vapor pressure deficit",
            query_definition="Daily minimum vapor pressure deficit",
            candidate={"label": "pressure", "definition": "A physical quality that inheres in a bearer by virtue of the bearer's amount of force per unit area", "iri": "PATO:0001025", "source_ontology": "PATO"},
        )
        # "pressure" is much more general than "vapor pressure deficit"
        assert result["match_type"] in ("weak", "no_match")
        assert result["combined_score"] < 0.3
        assert result["specificity_ratio"] < 0.5

    def test_related_but_different_concept(self, xref):
        """'air temperature' should match 'temperature' moderately, not exactly."""
        result = xref.evaluate_match(
            query_label="air temperature",
            query_definition="Daily maximum air temperature at 2 meters height",
            candidate={"label": "temperature", "definition": "A physical quality of the thermal energy of a system", "iri": "PATO:0000146", "source_ontology": "PATO"},
        )
        # Related but not the same — temperature is broader
        assert result["combined_score"] < 0.7  # Not an exact match
        assert result["match_type"] in ("moderate", "weak", "strong")

    def test_completely_unrelated_scores_zero(self, xref):
        """'food access' should not match 'solar irradiance'."""
        result = xref.evaluate_match(
            query_label="food access",
            query_definition="Population count beyond 1 mile from supermarket",
            candidate={"label": "solar irradiance", "definition": "Electromagnetic radiation emitted by the sun", "iri": "test:999", "source_ontology": "ENVO"},
        )
        assert result["match_type"] == "no_match"
        assert result["combined_score"] < 0.15

    def test_evaluate_matches_filters_and_ranks(self, xref):
        """evaluate_matches should filter out bad matches and rank good ones."""
        candidates = [
            {"label": "precipitation", "definition": "Water falling from clouds", "iri": "ENVO:1", "source_ontology": "ENVO"},
            {"label": "pressure", "definition": "Force per unit area", "iri": "PATO:1", "source_ontology": "PATO"},
            {"label": "chemical precipitation", "definition": "Precipitation of dissolved chemicals", "iri": "ENVO:2", "source_ontology": "ENVO"},
        ]
        results = xref.evaluate_matches(
            query_label="precipitation",
            query_definition="Daily total precipitation (rain and melted snow)",
            candidates=candidates,
            min_score=0.2,
        )
        # Results should be ranked by score
        if len(results) >= 2:
            assert results[0]["combined_score"] >= results[1]["combined_score"]
        # "precipitation" should score higher than "pressure"
        labels = [r["candidate_label"] for r in results]
        if "pressure" in labels:
            pressure_idx = labels.index("pressure")
            precip_idx = labels.index("precipitation") if "precipitation" in labels else -1
            if precip_idx >= 0:
                assert precip_idx < pressure_idx  # precipitation ranked higher

    def test_sulfate_matches_sulfate_not_sulfur(self, xref):
        """'sulfate component of PM2.5' should match CHEBI 'sulfate', not just 'sulfur'."""
        sulfate_match = xref.evaluate_match(
            query_label="sulfate",
            query_definition="Annual mean sulfate component of PM2.5",
            candidate={"label": "sulfate", "definition": "A sulfur oxoanion", "iri": "CHEBI:16189", "source_ontology": "CHEBI"},
        )
        sulfur_match = xref.evaluate_match(
            query_label="sulfate",
            query_definition="Annual mean sulfate component of PM2.5",
            candidate={"label": "sulfur", "definition": "A chemical element", "iri": "CHEBI:26833", "source_ontology": "CHEBI"},
        )
        assert sulfate_match["combined_score"] > sulfur_match["combined_score"]
