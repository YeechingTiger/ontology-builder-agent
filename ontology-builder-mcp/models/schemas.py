from __future__ import annotations
from pydantic import BaseModel, Field
from typing import Any


class VariableExtractionRecord(BaseModel):
    """Output of parser skills. One record per extracted variable."""
    original_name: str
    description: str
    unit: str | None = None
    data_type: str | None = Field(None, pattern="^(integer|float|string|boolean|categorical)$")
    source_dataset: str
    source_format: str = Field(..., pattern="^(csv|excel|pdf|netcdf|xml|web|rest_api)$")
    spatial_resolution: str | None = None
    temporal_resolution: str | None = None
    temporal_coverage: str | None = None
    coding_system: str | None = None
    raw_context: str | None = None
    confidence: float = Field(..., ge=0.0, le=1.0)


class ExtractionResult(BaseModel):
    """Container for a full parser run."""
    source_dataset: str
    source_url_or_path: str
    extraction_date: str
    parser_skill: str
    status: str = Field(..., pattern="^(success|partial|failed)$")
    variables: list[VariableExtractionRecord] = []
    notes: str | None = None


class ToolResponse(BaseModel):
    """Standard MCP tool response wrapper."""
    success: bool
    data: Any = None
    error: ToolError | None = None


class ToolError(BaseModel):
    """Error detail for failed tool calls."""
    code: str = Field(..., pattern="^(NOT_FOUND|DUPLICATE|VALIDATION_ERROR|EXTERNAL_API_ERROR|PERSISTENCE_ERROR|REASONER_ERROR|SPARQL_ERROR|PATTERN_ERROR)$")
    message: str


# Canonical enums for the Normalizer
SPATIAL_RESOLUTIONS = [
    "point", "grid_250m", "grid_500m", "grid_800m", "grid_1km", "grid_4km",
    "census_block_group", "census_tract", "zcta5", "county", "state", "national", "global",
]

TEMPORAL_RESOLUTIONS = [
    "sub_daily", "daily", "biweekly", "monthly", "annual", "multi_year", "static",
]
