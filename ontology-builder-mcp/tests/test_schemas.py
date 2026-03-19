import pytest
from models.schemas import (
    VariableExtractionRecord,
    ExtractionResult,
    ToolResponse,
    ToolError,
)


def test_valid_extraction_record():
    rec = VariableExtractionRecord(
        original_name="lapophalf",
        description="Low access population at 1/2 mile",
        unit="count",
        data_type="integer",
        source_dataset="USDA_FARA",
        source_format="excel",
        spatial_resolution="tract",
        temporal_resolution="annual",
        temporal_coverage="2019",
        confidence=1.0,
    )
    assert rec.original_name == "lapophalf"
    assert rec.confidence == 1.0


def test_extraction_record_rejects_invalid_data_type():
    with pytest.raises(Exception):
        VariableExtractionRecord(
            original_name="x",
            description="x",
            data_type="number",  # invalid
            source_dataset="test",
            source_format="csv",
            confidence=0.9,
        )


def test_extraction_record_rejects_confidence_out_of_range():
    with pytest.raises(Exception):
        VariableExtractionRecord(
            original_name="x",
            description="x",
            source_dataset="test",
            source_format="csv",
            confidence=1.5,
        )


def test_extraction_result_container():
    result = ExtractionResult(
        source_dataset="USDA_FARA",
        source_url_or_path="/path/to/file.xlsx",
        extraction_date="2026-03-18",
        parser_skill="parse-tabular",
        status="success",
        variables=[],
        notes="No variables extracted from admin tab",
    )
    assert result.status == "success"
    assert result.variables == []


def test_tool_response_success():
    resp = ToolResponse(success=True, data={"iri": "spaceo:PM25"})
    assert resp.success is True
    assert resp.error is None


def test_tool_response_error():
    resp = ToolResponse(
        success=False,
        error=ToolError(code="NOT_FOUND", message="Class not found"),
    )
    assert resp.success is False
    assert resp.error.code == "NOT_FOUND"
