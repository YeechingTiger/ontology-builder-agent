# Ontology Builder Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Claude Code-powered agent (MCP server + skills) that ingests exposome data dictionaries, cross-references biomedical ontologies, and produces formal OWL ontologies with a unified data catalog.

**Architecture:** Python MCP server (FastMCP + owlready2 + rdflib) provides atomic ontology CRUD, query, cross-reference, and export tools. Claude Code skills (markdown prompt files) handle all reasoning: parsing data dictionaries, normalizing variables, aligning with external ontologies, and generating OWL class hierarchies. An orchestrator skill coordinates the pipeline with configurable autonomy modes.

**Tech Stack:** Python 3.9+, FastMCP, owlready2, rdflib, httpx (for BioPortal/OLS4 APIs), pytest, openpyxl

**Spec:** `docs/superpowers/specs/2026-03-18-ontology-builder-agent-design.md`

---

## File Structure

```
ontology-builder-mcp/
  pyproject.toml                    # Project metadata, dependencies, entry points
  server.py                         # FastMCP server — registers all tools
  engine/
    __init__.py
    store.py                        # owlready2 wrapper — create/read/update/delete classes and properties
    query.py                        # search_classes, find_similar, get_hierarchy, validate_ontology
    xref.py                         # BioPortal + OLS4 API clients with caching
    merge.py                        # propose_merge, execute_merge, diff_ontologies, import_batch
    export.py                       # Turtle/RDF-XML serialization, markdown catalog generation
  models/
    __init__.py
    schemas.py                      # Pydantic models: VariableExtractionRecord, ExtractionResult, ToolResponse
  config.yaml                       # BioPortal API key, default namespace, cache TTL
  data/                             # Runtime data directory (gitignored except .gitkeep)
    .gitkeep
  tests/
    __init__.py
    conftest.py                     # Shared fixtures: temp ontology, mock BioPortal
    test_store.py                   # Tests for CRUD operations
    test_query.py                   # Tests for search, hierarchy, similarity, validation
    test_xref.py                    # Tests for BioPortal/OLS4 clients
    test_merge.py                   # Tests for merge/diff operations
    test_export.py                  # Tests for OWL/catalog export
    test_schemas.py                 # Tests for Pydantic model validation
    test_server.py                  # Integration tests for MCP tool registration and responses

.claude/skills/
  ontology-orchestrator.md          # Top-level entry point — workflow + autonomy modes
  parse-tabular.md                  # CSV/Excel deterministic parser
  parse-pdf.md                      # PDF codebook LLM parser
  parse-netcdf-meta.md              # NetCDF/XML metadata deterministic parser
  parse-web.md                      # Web page/REST endpoint hybrid parser
  normalizer.md                     # Unit/type/resolution standardization
  alignment.md                      # Cross-reference and ontology placement
  generator.md                      # Bottom-up OWL hierarchy construction
```

---

## Task 1: Project Scaffolding and Pydantic Schemas

**Files:**
- Create: `ontology-builder-mcp/pyproject.toml`
- Create: `ontology-builder-mcp/models/__init__.py`
- Create: `ontology-builder-mcp/models/schemas.py`
- Create: `ontology-builder-mcp/engine/__init__.py`
- Create: `ontology-builder-mcp/data/.gitkeep`
- Create: `ontology-builder-mcp/config.yaml`
- Create: `ontology-builder-mcp/tests/__init__.py`
- Create: `ontology-builder-mcp/tests/test_schemas.py`

- [ ] **Step 1: Create project directory and pyproject.toml**

```bash
mkdir -p ontology-builder-mcp/{engine,models,data,tests}
```

```toml
# ontology-builder-mcp/pyproject.toml
[project]
name = "ontology-builder-mcp"
version = "0.1.0"
description = "MCP server for exposome ontology building"
requires-python = ">=3.9"
dependencies = [
    "mcp[cli]>=1.0.0",
    "owlready2>=0.46",
    "rdflib>=7.0.0",
    "httpx>=0.27.0",
    "pydantic>=2.0.0",
    "openpyxl>=3.1.0",
    "pyyaml>=6.0",
]

[project.optional-dependencies]
dev = ["pytest>=8.0", "pytest-asyncio>=0.23"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

- [ ] **Step 2: Create Pydantic schemas**

```python
# ontology-builder-mcp/models/schemas.py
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
    code: str = Field(..., pattern="^(NOT_FOUND|DUPLICATE|VALIDATION_ERROR|EXTERNAL_API_ERROR|PERSISTENCE_ERROR)$")
    message: str


# Canonical enums for the Normalizer
SPATIAL_RESOLUTIONS = [
    "point", "grid_250m", "grid_500m", "grid_800m", "grid_1km", "grid_4km",
    "census_block_group", "census_tract", "zcta5", "county", "state", "national", "global",
]

TEMPORAL_RESOLUTIONS = [
    "sub_daily", "daily", "biweekly", "monthly", "annual", "multi_year", "static",
]
```

- [ ] **Step 3: Create `__init__.py` files and config.yaml**

```python
# ontology-builder-mcp/models/__init__.py
# ontology-builder-mcp/engine/__init__.py
# ontology-builder-mcp/tests/__init__.py
# (all empty)
```

```yaml
# ontology-builder-mcp/config.yaml
namespace: "http://spacescans.org/ontology/spaceo#"
bioportal_api_key: ""  # Set via environment variable BIOPORTAL_API_KEY
bioportal_base_url: "https://data.bioontology.org"
ols_base_url: "https://www.ebi.ac.uk/ols4/api"
cache_ttl_days: 7
target_ontologies:
  - "ExO"
  - "ENVO"
  - "CHEBI"
  - "HHEAR"
```

- [ ] **Step 4: Write schema validation tests**

```python
# ontology-builder-mcp/tests/test_schemas.py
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
```

- [ ] **Step 5: Run tests to verify schemas**

Run: `cd ontology-builder-mcp && pip install -e ".[dev]" && pytest tests/test_schemas.py -v`
Expected: All 6 tests PASS

- [ ] **Step 6: Commit**

```bash
git add ontology-builder-mcp/
git commit -m "feat: scaffold ontology-builder-mcp project with Pydantic schemas"
```

---

## Task 2: OWL Store Engine (CRUD)

**Files:**
- Create: `ontology-builder-mcp/engine/store.py`
- Create: `ontology-builder-mcp/tests/conftest.py`
- Create: `ontology-builder-mcp/tests/test_store.py`

- [ ] **Step 1: Write conftest.py with shared fixtures**

```python
# ontology-builder-mcp/tests/conftest.py
import os
import tempfile
import pytest
from owlready2 import get_ontology, default_world


@pytest.fixture
def temp_onto():
    """Create a fresh temporary ontology for each test."""
    # Use a unique temp file for each test to avoid cross-contamination
    fd, db_path = tempfile.mkstemp(suffix=".sqlite3")
    os.close(fd)
    os.unlink(db_path)  # owlready2 will create it

    # Reset owlready2 world
    default_world.close()
    default_world.set_backend(filename=db_path)

    onto = get_ontology("http://spacescans.org/ontology/spaceo#")
    with onto:
        pass  # empty ontology

    yield onto

    default_world.close()
    if os.path.exists(db_path):
        os.unlink(db_path)
```

- [ ] **Step 2: Write failing tests for store CRUD**

```python
# ontology-builder-mcp/tests/test_store.py
import pytest
from engine.store import OntologyStore


@pytest.fixture
def store(temp_onto):
    return OntologyStore(temp_onto)


def test_create_class_basic(store):
    iri = store.create_class(
        label="PM25",
        definition="Fine particulate matter with diameter <= 2.5 micrometers",
    )
    assert iri is not None
    assert "PM25" in iri


def test_create_class_with_parent(store):
    parent_iri = store.create_class(label="AirQuality", definition="Air quality variables")
    child_iri = store.create_class(
        label="PM25",
        definition="Fine particulate matter",
        parent_iri=parent_iri,
    )
    cls = store.get_class(child_iri)
    assert cls is not None
    assert cls["parent_iri"] == parent_iri


def test_create_class_with_annotations(store):
    iri = store.create_class(
        label="PM25",
        definition="Fine particulate matter",
        source="ACAG_V5",
        original_name="PM25",
        annotations={"spaceo_confidence": "0.95"},
    )
    cls = store.get_class(iri)
    assert cls["annotations"]["dcterms:source"] == "ACAG_V5"
    assert cls["annotations"]["spaceo:originalName"] == "PM25"
    assert "dcterms:created" in cls["annotations"]  # auto-set


def test_add_equivalence(store):
    iri = store.create_class(label="PM25", definition="Fine particulate matter")
    store.add_equivalence(iri, "http://purl.obolibrary.org/obo/CHEBI_53243")
    cls = store.get_class(iri)
    assert "owl:equivalentClass" in cls["annotations"]


def test_add_see_also(store):
    iri = store.create_class(label="PM25", definition="Fine particulate matter")
    store.add_see_also(iri, "http://purl.obolibrary.org/obo/ENVO_01000744")
    # seeAlso is stored; verify no error
    assert store.get_class(iri) is not None


def test_create_class_duplicate_label_returns_error(store):
    store.create_class(label="PM25", definition="First")
    result = store.create_class(label="PM25", definition="Second")
    assert result is None  # or raises


def test_get_class_by_label(store):
    iri = store.create_class(label="PM25", definition="Fine particulate matter")
    cls = store.get_class(label="PM25")
    assert cls is not None
    assert cls["iri"] == iri


def test_get_class_not_found(store):
    result = store.get_class(label="NonExistent")
    assert result is None


def test_update_class(store):
    iri = store.create_class(label="PM25", definition="Old definition")
    store.update_class(iri, fields_to_update={"definition": "Updated definition"})
    cls = store.get_class(iri)
    assert cls["definition"] == "Updated definition"


def test_remove_class(store):
    iri = store.create_class(label="PM25", definition="Fine particulate matter")
    removed = store.remove_class(iri)
    assert iri in removed
    assert store.get_class(iri) is None


def test_create_property(store):
    class_iri = store.create_class(label="PM25", definition="Fine particulate matter")
    prop_iri = store.create_property(
        label="hasUnit",
        domain_iri=class_iri,
        range_type="string",
        property_type="data",
    )
    assert prop_iri is not None


def test_add_annotation(store):
    iri = store.create_class(label="PM25", definition="Fine particulate matter")
    store.add_annotation(iri, "skos:altLabel", "Particulate Matter 2.5")
    cls = store.get_class(iri)
    assert "Particulate Matter 2.5" in cls["annotations"].get("skos:altLabel", [])
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `cd ontology-builder-mcp && pytest tests/test_store.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'engine.store'`

- [ ] **Step 4: Implement OntologyStore**

Note on OWL annotation properties: owlready2 maps `rdfs:comment` and `rdfs:label` natively. For `skos:definition`, `dcterms:source`, `dcterms:created`, and custom `spaceo:*` properties, we import the SKOS and Dublin Core namespaces and define custom annotation properties in the ontology namespace. `owl:equivalentClass` is handled via owlready2's `equivalent_to` axiom, NOT as a string annotation.

Tests must run sequentially (`pytest -p no:xdist`) because owlready2 uses global state (`default_world`).

```python
# ontology-builder-mcp/engine/store.py
from __future__ import annotations
import shutil
from datetime import datetime, timezone
from owlready2 import (
    get_ontology,
    Thing,
    DataProperty,
    ObjectProperty,
    AnnotationProperty,
    default_world,
)
import owlready2


class OntologyStore:
    """Wraps owlready2 for CRUD operations on an OWL ontology."""

    def __init__(self, onto):
        self.onto = onto
        self._db_path = None  # set externally for checkpoint support
        self._ensure_annotation_properties()

    def _ensure_annotation_properties(self):
        """Create annotation properties for skos, dcterms, and spaceo namespaces."""
        with self.onto:
            # Define annotation properties if they don't exist
            if not self.onto["skos_definition"]:
                type("skos_definition", (AnnotationProperty,), {"namespace": self.onto})
            if not self.onto["skos_altLabel"]:
                type("skos_altLabel", (AnnotationProperty,), {"namespace": self.onto})
            if not self.onto["dcterms_source"]:
                type("dcterms_source", (AnnotationProperty,), {"namespace": self.onto})
            if not self.onto["dcterms_created"]:
                type("dcterms_created", (AnnotationProperty,), {"namespace": self.onto})
            for name in [
                "spaceo_originalName", "spaceo_confidence", "spaceo_approvalMethod",
                "spaceo_spatialResolution", "spaceo_temporalResolution",
            ]:
                if not self.onto[name]:
                    type(name, (AnnotationProperty,), {"namespace": self.onto})

    def create_class(
        self,
        label: str,
        definition: str,
        parent_iri: str | None = None,
        source: str | None = None,
        original_name: str | None = None,
        annotations: dict | None = None,
    ) -> str | None:
        """Create a new OWL class. Returns IRI or None if duplicate."""
        # Check for duplicate by Python class name
        if self.onto[label]:
            return None

        with self.onto:
            # Determine parent
            if parent_iri:
                parent = self.onto[self._local_name(parent_iri)]
                if parent is None:
                    parent = Thing
            else:
                parent = Thing

            # Create class
            cls = type(label, (parent,), {"namespace": self.onto})

            # Set standard annotations (using proper OWL annotation properties)
            cls.label = [label]
            cls.skos_definition = [definition]
            cls.dcterms_created = [datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")]

            if source:
                cls.dcterms_source = [source]

            if original_name:
                cls.spaceo_originalName = [original_name]

            # Set custom annotations
            if annotations:
                for key, value in annotations.items():
                    # Handle owl:equivalentClass as a proper axiom, not annotation
                    if key == "owl:equivalentClass":
                        # Store as comment for now; actual axiom set via add_equivalence()
                        continue
                    prop_name = key.replace(":", "_").replace("/", "_")
                    if hasattr(cls, prop_name):
                        setattr(cls, prop_name, [value])

        return cls.iri

    def add_equivalence(self, local_iri: str, external_iri: str) -> bool:
        """Add owl:equivalentClass axiom between a local class and external IRI."""
        cls = self.onto[self._local_name(local_iri)]
        if cls is None:
            return False
        with self.onto:
            # Check if external class already exists locally
            ext_cls = self.onto[self._local_name(external_iri)]
            if ext_cls is None:
                # Create a stub class under the external ontology's namespace
                # so the serialized IRI preserves the original namespace
                if "#" in external_iri:
                    ext_ns = external_iri.rsplit("#", 1)[0] + "#"
                else:
                    ext_ns = external_iri.rsplit("/", 1)[0] + "/"
                ext_onto = get_ontology(ext_ns)
                with ext_onto:
                    ext_cls = type(self._local_name(external_iri), (Thing,), {"namespace": ext_onto})
            cls.equivalent_to.append(ext_cls)
        return True

    def add_see_also(self, local_iri: str, related_iri: str) -> bool:
        """Add rdfs:seeAlso link between a local class and a related external IRI."""
        cls = self.onto[self._local_name(local_iri)]
        if cls is None:
            return False
        with self.onto:
            if not hasattr(cls, "seeAlso"):
                cls.seeAlso = []
            current = list(cls.seeAlso) if cls.seeAlso else []
            current.append(related_iri)
            cls.seeAlso = current
        return True

    def get_class(
        self,
        iri: str | None = None,
        label: str | None = None,
    ) -> dict | None:
        """Retrieve class details by IRI or label. Returns dict or None."""
        cls = None
        if iri:
            cls = self.onto[self._local_name(iri)]
        elif label:
            cls = self.onto[label]

        if cls is None:
            return None

        # Build parent IRI
        parents = [p for p in cls.is_a if p is not Thing and hasattr(p, "iri")]
        parent_iri = parents[0].iri if parents else None

        # Collect annotations using proper OWL properties
        annots = {}
        if cls.label:
            annots["rdfs:label"] = cls.label[0]
        if hasattr(cls, "skos_definition") and cls.skos_definition:
            annots["skos:definition"] = cls.skos_definition[0]
        if hasattr(cls, "dcterms_source") and cls.dcterms_source:
            annots["dcterms:source"] = cls.dcterms_source[0]
        if hasattr(cls, "dcterms_created") and cls.dcterms_created:
            annots["dcterms:created"] = cls.dcterms_created[0]
        if hasattr(cls, "spaceo_originalName") and cls.spaceo_originalName:
            annots["spaceo:originalName"] = cls.spaceo_originalName[0]
        if hasattr(cls, "spaceo_confidence") and cls.spaceo_confidence:
            annots["spaceo:confidence"] = cls.spaceo_confidence[0]
        if hasattr(cls, "spaceo_approvalMethod") and cls.spaceo_approvalMethod:
            annots["spaceo:approvalMethod"] = cls.spaceo_approvalMethod[0]
        if hasattr(cls, "skos_altLabel") and cls.skos_altLabel:
            annots["skos:altLabel"] = list(cls.skos_altLabel)

        # Equivalence axioms
        equiv = [eq.iri for eq in cls.equivalent_to if hasattr(eq, "iri")]
        if equiv:
            annots["owl:equivalentClass"] = equiv

        return {
            "iri": cls.iri,
            "label": cls.label[0] if cls.label else None,
            "definition": cls.skos_definition[0] if hasattr(cls, "skos_definition") and cls.skos_definition else None,
            "parent_iri": parent_iri,
            "annotations": annots,
        }

    def update_class(self, iri: str, fields_to_update: dict) -> bool:
        """Update class fields. Returns True on success."""
        cls = self.onto[self._local_name(iri)]
        if cls is None:
            return False

        with self.onto:
            if "definition" in fields_to_update:
                cls.skos_definition = [fields_to_update["definition"]]
            if "label" in fields_to_update:
                cls.label = [fields_to_update["label"]]
            if "parent_iri" in fields_to_update:
                new_parent = self.onto[self._local_name(fields_to_update["parent_iri"])]
                if new_parent:
                    cls.is_a = [new_parent]

        return True

    def remove_class(self, iri: str, cascade: bool = False) -> list[str]:
        """Remove a class. Returns list of removed IRIs."""
        cls = self.onto[self._local_name(iri)]
        if cls is None:
            return []

        removed = [cls.iri]
        if cascade:
            for sub in cls.subclasses():
                removed.append(sub.iri)

        with self.onto:
            for r_iri in removed:
                c = self.onto[self._local_name(r_iri)]
                if c:
                    owlready2.destroy_entity(c)

        return removed

    def create_property(
        self,
        label: str,
        domain_iri: str,
        range_type: str,
        property_type: str = "data",
    ) -> str | None:
        """Create a data or object property. Returns IRI."""
        domain_cls = self.onto[self._local_name(domain_iri)]
        if domain_cls is None:
            return None

        with self.onto:
            if property_type == "data":
                prop = type(label, (DataProperty,), {
                    "namespace": self.onto,
                    "domain": [domain_cls],
                    "range": [str],  # simplified for v1
                })
            else:
                prop = type(label, (ObjectProperty,), {
                    "namespace": self.onto,
                    "domain": [domain_cls],
                })

        return prop.iri

    def add_annotation(self, class_iri: str, annotation_property: str, value: str) -> bool:
        """Add an annotation to a class."""
        cls = self.onto[self._local_name(class_iri)]
        if cls is None:
            return False

        with self.onto:
            if annotation_property == "skos:altLabel":
                current = list(cls.skos_altLabel) if hasattr(cls, "skos_altLabel") and cls.skos_altLabel else []
                current.append(value)
                cls.skos_altLabel = current
            elif annotation_property == "skos:definition":
                cls.skos_definition = [value]
            elif annotation_property == "dcterms:source":
                cls.dcterms_source = [value]
            else:
                prop_name = annotation_property.replace(":", "_")
                if hasattr(cls, prop_name):
                    setattr(cls, prop_name, [value])

        return True

    def save_checkpoint(self) -> str:
        """Save current state as a checkpoint. Returns checkpoint path."""
        self.onto.save()
        checkpoint_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        # Copy SQLite3 file as checkpoint
        if self._db_path:
            checkpoint_path = f"{self._db_path}.checkpoint.{checkpoint_id}"
            shutil.copy2(self._db_path, checkpoint_path)
            return checkpoint_path
        return checkpoint_id

    def restore_checkpoint(self, checkpoint_path: str) -> bool:
        """Restore ontology from a saved checkpoint by reloading the SQLite3 file."""
        if not self._db_path or not checkpoint_path:
            return False
        import os
        if not os.path.exists(checkpoint_path):
            return False
        # Close current world, restore checkpoint, reopen
        default_world.close()
        shutil.copy2(checkpoint_path, self._db_path)
        default_world.set_backend(filename=self._db_path)
        self.onto = get_ontology(self.onto.base_iri).load()
        return True

    @staticmethod
    def _local_name(iri: str) -> str:
        """Extract local name from IRI (after # or last /)."""
        if "#" in iri:
            return iri.split("#")[-1]
        return iri.rsplit("/", 1)[-1]
```

- [ ] **Step 5: Run tests**

Run: `cd ontology-builder-mcp && pytest tests/test_store.py -v`
Expected: All 11 tests PASS

- [ ] **Step 6: Commit**

```bash
git add ontology-builder-mcp/engine/store.py ontology-builder-mcp/tests/
git commit -m "feat: implement OntologyStore with CRUD operations"
```

---

## Task 3: Query Engine

**Files:**
- Create: `ontology-builder-mcp/engine/query.py`
- Create: `ontology-builder-mcp/tests/test_query.py`

- [ ] **Step 1: Write failing tests for query operations**

```python
# ontology-builder-mcp/tests/test_query.py
import pytest
from engine.store import OntologyStore
from engine.query import QueryEngine


@pytest.fixture
def populated_store(temp_onto):
    """Store pre-loaded with a small test hierarchy."""
    store = OntologyStore(temp_onto)
    # Build: NaturalEnvironment > AirQuality > PM25, PM10
    env_iri = store.create_class(label="NaturalEnvironment", definition="Natural environment exposures")
    aq_iri = store.create_class(label="AirQuality", definition="Air quality variables", parent_iri=env_iri)
    store.create_class(label="PM25", definition="Fine particulate matter <= 2.5 um", parent_iri=aq_iri)
    store.create_class(label="PM10", definition="Particulate matter <= 10 um", parent_iri=aq_iri)
    store.create_class(label="Temperature", definition="Ambient temperature", parent_iri=env_iri)
    return store


@pytest.fixture
def query(populated_store, temp_onto):
    return QueryEngine(temp_onto, populated_store)


def test_search_exact(query):
    results = query.search_classes("PM25", match_type="exact")
    assert len(results) == 1
    assert results[0]["label"] == "PM25"


def test_search_fuzzy(query):
    results = query.search_classes("particulate matter", match_type="fuzzy")
    assert len(results) >= 1
    labels = [r["label"] for r in results]
    assert "PM25" in labels or "PM10" in labels


def test_search_no_results(query):
    results = query.search_classes("nonexistent_xyz", match_type="exact")
    assert len(results) == 0


def test_get_hierarchy(query):
    tree = query.get_hierarchy()
    assert tree is not None
    # Should have NaturalEnvironment at top level
    top_labels = [n["label"] for n in tree]
    assert "NaturalEnvironment" in top_labels


def test_get_hierarchy_from_root(query):
    tree = query.get_hierarchy(root_label="AirQuality")
    assert tree is not None
    assert tree[0]["label"] == "AirQuality"
    child_labels = [c["label"] for c in tree[0].get("children", [])]
    assert "PM25" in child_labels
    assert "PM10" in child_labels


def test_get_children(query):
    children = query.get_children(label="AirQuality")
    labels = [c["label"] for c in children]
    assert "PM25" in labels
    assert "PM10" in labels


def test_get_ancestors(query):
    ancestors = query.get_ancestors(label="PM25")
    labels = [a["label"] for a in ancestors]
    assert "AirQuality" in labels
    assert "NaturalEnvironment" in labels


def test_find_similar(query):
    # "fine particulate" should match "PM25" via definition overlap ("Fine particulate matter <= 2.5 um")
    results = query.find_similar(label="fine particulate", definition="particulate matter small diameter", threshold=0.3)
    assert len(results) >= 1
    labels = [r["label"] for r in results]
    assert "PM25" in labels or "PM10" in labels


def test_find_similar_below_threshold(query):
    results = query.find_similar(label="rainfall", definition="water from sky", threshold=0.9)
    assert len(results) == 0


def test_list_properties(query, populated_store):
    iri = populated_store.onto["PM25"].iri
    populated_store.create_property("hasUnit", iri, "string", "data")
    props = query.list_properties(label="PM25")
    assert len(props) >= 1


def test_validate_ontology(query):
    report = query.validate_ontology()
    assert "errors" in report
    assert "warnings" in report
    assert report["errors"] == []


def test_get_stats(query):
    stats = query.get_stats()
    assert stats["class_count"] == 5
    assert stats["max_depth"] >= 2
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd ontology-builder-mcp && pytest tests/test_query.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'engine.query'`

- [ ] **Step 3: Implement QueryEngine**

```python
# ontology-builder-mcp/engine/query.py
from __future__ import annotations
import re
from owlready2 import Thing


class QueryEngine:
    """Search, hierarchy traversal, similarity, and validation for the ontology."""

    def __init__(self, onto, store):
        self.onto = onto
        self.store = store

    def search_classes(
        self,
        query: str,
        match_type: str = "fuzzy",
        limit: int = 10,
    ) -> list[dict]:
        """Search classes by label/definition. match_type: exact, fuzzy, semantic (falls back to fuzzy in v1)."""
        if match_type == "semantic":
            match_type = "fuzzy"  # v1 fallback

        results = []
        query_lower = query.lower()
        query_tokens = self._tokenize(query_lower)

        for cls in self.onto.classes():
            label = cls.label[0] if cls.label else cls.name
            definition = cls.skos_definition[0] if hasattr(cls, "skos_definition") and cls.skos_definition else ""

            if match_type == "exact":
                if label.lower() == query_lower:
                    results.append({"label": label, "iri": cls.iri, "score": 1.0})
            else:
                # Fuzzy: Jaccard on tokens
                label_tokens = self._tokenize(label.lower())
                def_tokens = self._tokenize(definition.lower())
                label_score = self._jaccard(query_tokens, label_tokens)
                def_score = self._jaccard(query_tokens, def_tokens)
                combined = 0.7 * label_score + 0.3 * def_score
                if combined > 0.1:  # low threshold to include partial matches
                    results.append({"label": label, "iri": cls.iri, "score": combined})

        results.sort(key=lambda r: r["score"], reverse=True)
        return results[:limit]

    def get_hierarchy(self, root_label: str | None = None, depth: int | None = None) -> list[dict]:
        """Return the class tree as nested dicts."""
        if root_label:
            root = self.onto[root_label]
            if root is None:
                return []
            return [self._build_tree(root, depth, 0)]
        else:
            # Find top-level classes (direct children of Thing)
            top = [cls for cls in self.onto.classes() if Thing in cls.is_a]
            return [self._build_tree(cls, depth, 0) for cls in top]

    def get_children(self, iri: str | None = None, label: str | None = None) -> list[dict]:
        """Return direct subclasses."""
        cls = self.onto[label] if label else self.onto[self.store._local_name(iri)]
        if cls is None:
            return []
        return [
            {"label": sub.label[0] if sub.label else sub.name, "iri": sub.iri}
            for sub in cls.subclasses()
        ]

    def get_ancestors(self, iri: str | None = None, label: str | None = None) -> list[dict]:
        """Return path to root (excluding Thing)."""
        cls = self.onto[label] if label else self.onto[self.store._local_name(iri)]
        if cls is None:
            return []

        ancestors = []
        current = cls
        while True:
            parents = [p for p in current.is_a if p is not Thing and hasattr(p, "iri")]
            if not parents:
                break
            parent = parents[0]
            ancestors.append({"label": parent.label[0] if parent.label else parent.name, "iri": parent.iri})
            current = parent
        return ancestors

    def find_similar(
        self,
        label: str,
        definition: str = "",
        threshold: float = 0.7,
    ) -> list[dict]:
        """Find near-duplicate classes using Jaccard similarity."""
        query_label_tokens = self._tokenize(label.lower())
        query_def_tokens = self._tokenize(definition.lower())
        results = []

        for cls in self.onto.classes():
            cls_label = cls.label[0] if cls.label else cls.name
            cls_def = cls.skos_definition[0] if hasattr(cls, "skos_definition") and cls.skos_definition else ""
            label_sim = self._jaccard(query_label_tokens, self._tokenize(cls_label.lower()))
            def_sim = self._jaccard(query_def_tokens, self._tokenize(cls_def.lower()))
            score = 0.7 * label_sim + 0.3 * def_sim
            if score >= threshold:
                results.append({"label": cls_label, "iri": cls.iri, "score": round(score, 3)})

        results.sort(key=lambda r: r["score"], reverse=True)
        return results

    def list_properties(self, iri: str | None = None, label: str | None = None) -> list[dict]:
        """List all properties where this class is in the domain."""
        cls = self.onto[label] if label else self.onto[self.store._local_name(iri)]
        if cls is None:
            return []

        props = []
        for prop in self.onto.properties():
            if hasattr(prop, "domain") and cls in prop.domain:
                props.append({
                    "label": prop.label[0] if prop.label else prop.name,
                    "iri": prop.iri,
                    "type": "data" if hasattr(prop, "range") and prop.range and isinstance(prop.range[0], type) else "object",
                })
        return props

    def validate_ontology(self) -> dict:
        """Check consistency and find orphans. Returns report dict."""
        errors = []
        warnings = []

        # Check for classes without labels
        for cls in self.onto.classes():
            if not cls.label and cls.name != "Thing":
                warnings.append(f"Class {cls.iri} has no rdfs:label")

        # Check for classes without definitions
        for cls in self.onto.classes():
            if not (hasattr(cls, "skos_definition") and cls.skos_definition):
                warnings.append(f"Class {cls.iri} has no definition")

        # Check for orphan classes (no parent except Thing, and no children)
        for cls in self.onto.classes():
            parents = [p for p in cls.is_a if p is not Thing and hasattr(p, "iri")]
            children = list(cls.subclasses())
            if not parents and not children:
                warnings.append(f"Orphan class: {cls.iri}")

        return {"errors": errors, "warnings": warnings}

    def get_stats(self) -> dict:
        """Return ontology statistics."""
        classes = list(self.onto.classes())
        class_count = len(classes)

        # Compute max depth
        max_depth = 0
        for cls in classes:
            depth = 0
            current = cls
            while True:
                parents = [p for p in current.is_a if p is not Thing and hasattr(p, "iri")]
                if not parents:
                    break
                current = parents[0]
                depth += 1
            max_depth = max(max_depth, depth)

        # Collect sources
        sources = set()
        for cls in classes:
            if hasattr(cls, "dcterms_source") and cls.dcterms_source:
                sources.update(cls.dcterms_source)

        return {
            "class_count": class_count,
            "max_depth": max_depth,
            "sources": list(sources),
            "property_count": len(list(self.onto.properties())),
        }

    def _build_tree(self, cls, max_depth: int | None, current_depth: int) -> dict:
        """Recursively build a tree dict from a class."""
        node = {"label": cls.label[0] if cls.label else cls.name, "iri": cls.iri}
        if max_depth is not None and current_depth >= max_depth:
            return node
        children = list(cls.subclasses())
        if children:
            node["children"] = [self._build_tree(c, max_depth, current_depth + 1) for c in children]
        return node

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        """Split on whitespace, underscores, and CamelCase boundaries."""
        # Split CamelCase
        text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
        # Split on non-alphanumeric
        tokens = re.split(r"[^a-zA-Z0-9]+", text)
        return {t.lower() for t in tokens if t}

    @staticmethod
    def _jaccard(set_a: set, set_b: set) -> float:
        """Jaccard similarity between two token sets."""
        if not set_a or not set_b:
            return 0.0
        intersection = set_a & set_b
        union = set_a | set_b
        return len(intersection) / len(union)
```

- [ ] **Step 4: Run tests**

Run: `cd ontology-builder-mcp && pytest tests/test_query.py -v`
Expected: All 12 tests PASS

- [ ] **Step 5: Commit**

```bash
git add ontology-builder-mcp/engine/query.py ontology-builder-mcp/tests/test_query.py
git commit -m "feat: implement QueryEngine with search, hierarchy, similarity, validation"
```

---

## Task 4: Export Engine

**Files:**
- Create: `ontology-builder-mcp/engine/export.py`
- Create: `ontology-builder-mcp/tests/test_export.py`

- [ ] **Step 1: Write failing tests for export**

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd ontology-builder-mcp && pytest tests/test_export.py -v`
Expected: FAIL

- [ ] **Step 3: Implement ExportEngine**

```python
# ontology-builder-mcp/engine/export.py
from __future__ import annotations
import json
from owlready2 import Thing
from rdflib import Graph


class ExportEngine:
    """Handles OWL serialization and catalog generation."""

    def __init__(self, onto, store):
        self.onto = onto
        self.store = store

    def export_owl(self, format: str, output_path: str) -> str:
        """Serialize ontology to OWL file. Supports turtle, rdfxml, ntriples, jsonld."""
        if format == "rdfxml":
            # owlready2 native export
            self.onto.save(file=output_path, format="rdfxml")
            return output_path

        # For other formats, use rdflib bridge
        # First save to temp rdfxml, then convert
        import tempfile
        import os
        fd, tmp_path = tempfile.mkstemp(suffix=".rdf")
        os.close(fd)

        try:
            self.onto.save(file=tmp_path, format="rdfxml")
            g = Graph()
            g.parse(tmp_path, format="xml")

            format_map = {
                "turtle": "turtle",
                "ntriples": "nt",
                "jsonld": "json-ld",
            }
            rdflib_format = format_map.get(format, "turtle")
            g.serialize(destination=output_path, format=rdflib_format)
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

        return output_path

    def export_catalog(self, format: str, output_path: str) -> str:
        """Generate human-readable catalog. Supports markdown, json, yaml."""
        entries = []
        for cls in self.onto.classes():
            entry = self.store.get_class(iri=cls.iri)
            if entry:
                entries.append(entry)

        if format == "json":
            with open(output_path, "w") as f:
                json.dump(entries, f, indent=2)
        elif format == "yaml":
            import yaml
            with open(output_path, "w") as f:
                yaml.dump(entries, f, default_flow_style=False)
        else:  # markdown
            self._write_markdown_catalog(entries, output_path)

        return output_path

    def _write_markdown_catalog(self, entries: list[dict], output_path: str) -> None:
        """Write a markdown catalog grouped by hierarchy."""
        lines = ["# Exposome Variable Catalog\n"]

        # Group by top-level parent
        grouped: dict[str, list[dict]] = {}
        for entry in entries:
            # Walk up to find the top-level ancestor
            top = entry["label"]
            current_entry = entry
            while current_entry and current_entry.get("parent_iri"):
                parent_entry = self.store.get_class(iri=current_entry["parent_iri"])
                if not parent_entry:
                    break
                top = parent_entry["label"]
                current_entry = parent_entry  # walk up one level

            grouped.setdefault(top, []).append(entry)

        for group, items in grouped.items():
            lines.append(f"\n## {group}\n")
            for item in items:
                lines.append(f"### {item['label']}\n")
                lines.append(f"- **Definition:** {item.get('definition', 'N/A')}")
                annots = item.get("annotations", {})
                if annots.get("dcterms:source"):
                    lines.append(f"- **Source:** {annots['dcterms:source']}")
                if annots.get("spaceo:originalName"):
                    lines.append(f"- **Original Name:** {annots['spaceo:originalName']}")
                if item.get("parent_iri"):
                    parent = self.store.get_class(iri=item["parent_iri"])
                    if parent:
                        lines.append(f"- **Parent:** {parent['label']}")
                lines.append("")

        with open(output_path, "w") as f:
            f.write("\n".join(lines))
```

- [ ] **Step 4: Run tests**

Run: `cd ontology-builder-mcp && pytest tests/test_export.py -v`
Expected: All 4 tests PASS

- [ ] **Step 5: Commit**

```bash
git add ontology-builder-mcp/engine/export.py ontology-builder-mcp/tests/test_export.py
git commit -m "feat: implement ExportEngine with Turtle, RDF/XML, and catalog export"
```

---

## Task 5: FastMCP Server — Wire Up Phase 1 Tools

**Files:**
- Create: `ontology-builder-mcp/server.py`
- Create: `ontology-builder-mcp/tests/test_server.py`

- [ ] **Step 1: Write failing integration test**

```python
# ontology-builder-mcp/tests/test_server.py
"""Integration tests: verify MCP tools are registered and return correct ToolResponse format."""
import pytest
import json
from server import create_server


@pytest.fixture
def server(temp_onto):
    return create_server(temp_onto)


def test_server_has_store_tools(server):
    tool_names = [t.name for t in server.list_tools()]
    assert "create_class" in tool_names
    assert "get_class" in tool_names
    assert "update_class" in tool_names
    assert "remove_class" in tool_names
    assert "create_property" in tool_names
    assert "add_annotation" in tool_names


def test_server_has_query_tools(server):
    tool_names = [t.name for t in server.list_tools()]
    assert "search_classes" in tool_names
    assert "get_hierarchy" in tool_names
    assert "get_children" in tool_names
    assert "get_ancestors" in tool_names
    assert "find_similar" in tool_names
    assert "validate_ontology" in tool_names
    assert "get_stats" in tool_names


def test_server_has_export_tools(server):
    tool_names = [t.name for t in server.list_tools()]
    assert "export_owl" in tool_names
    assert "export_catalog" in tool_names


def test_server_has_merge_and_provenance_tools(server):
    tool_names = [t.name for t in server.list_tools()]
    assert "propose_merge" in tool_names
    assert "execute_merge" in tool_names
    assert "diff_ontologies" in tool_names
    assert "import_batch" in tool_names
    assert "get_provenance" in tool_names
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd ontology-builder-mcp && pytest tests/test_server.py -v`
Expected: FAIL

- [ ] **Step 3: Implement server.py**

```python
# ontology-builder-mcp/server.py
from __future__ import annotations
import os
import json
import tempfile
from mcp.server.fastmcp import FastMCP
from owlready2 import get_ontology, default_world
from engine.store import OntologyStore
from engine.query import QueryEngine
from engine.export import ExportEngine
from models.schemas import ToolResponse, ToolError


def create_server(onto=None) -> FastMCP:
    """Create and configure the MCP server."""
    mcp = FastMCP("ontology-builder")

    if onto is None:
        db_path = os.path.join(os.path.dirname(__file__), "data", "ontology.sqlite3")
        if os.path.exists(db_path):
            default_world.set_backend(filename=db_path)
        onto = get_ontology("http://spacescans.org/ontology/spaceo#")
        if not os.path.exists(db_path):
            with onto:
                pass  # initialize empty

    store = OntologyStore(onto)
    query = QueryEngine(onto, store)
    export = ExportEngine(onto, store)

    # --- Store tools ---

    @mcp.tool()
    def create_class(
        label: str,
        definition: str,
        parent_iri: str = "",
        source: str = "",
        original_name: str = "",
        annotations: str = "{}",
    ) -> str:
        """Create a new OWL class with label, definition, and optional parent/annotations."""
        annots = json.loads(annotations) if annotations else {}
        iri = store.create_class(
            label=label,
            definition=definition,
            parent_iri=parent_iri or None,
            source=source or None,
            original_name=original_name or None,
            annotations=annots,
        )
        if iri is None:
            return ToolResponse(success=False, error=ToolError(code="DUPLICATE", message=f"Class '{label}' already exists")).model_dump_json()
        return ToolResponse(success=True, data={"iri": iri}).model_dump_json()

    @mcp.tool()
    def get_class(iri: str = "", label: str = "") -> str:
        """Retrieve full details of an OWL class by IRI or label."""
        result = store.get_class(iri=iri or None, label=label or None)
        if result is None:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class not found")).model_dump_json()
        return ToolResponse(success=True, data=result).model_dump_json()

    @mcp.tool()
    def update_class(iri: str, fields_to_update: str = "{}") -> str:
        """Update an existing OWL class. fields_to_update is a JSON object."""
        fields = json.loads(fields_to_update)
        ok = store.update_class(iri, fields)
        if not ok:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class not found")).model_dump_json()
        return ToolResponse(success=True, data={"iri": iri}).model_dump_json()

    @mcp.tool()
    def remove_class(iri: str, cascade: bool = False) -> str:
        """Remove an OWL class. Set cascade=true to remove subclasses too."""
        removed = store.remove_class(iri, cascade)
        if not removed:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class not found")).model_dump_json()
        return ToolResponse(success=True, data={"removed": removed}).model_dump_json()

    @mcp.tool()
    def create_property(label: str, domain_iri: str, range_type: str, property_type: str = "data") -> str:
        """Create a data or object property on a class."""
        iri = store.create_property(label, domain_iri, range_type, property_type)
        if iri is None:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Domain class not found")).model_dump_json()
        return ToolResponse(success=True, data={"iri": iri}).model_dump_json()

    @mcp.tool()
    def add_annotation(class_iri: str, annotation_property: str, value: str) -> str:
        """Add an annotation to an OWL class."""
        ok = store.add_annotation(class_iri, annotation_property, value)
        if not ok:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class not found")).model_dump_json()
        return ToolResponse(success=True, data={"class_iri": class_iri}).model_dump_json()

    # --- Query tools ---

    @mcp.tool()
    def search_classes(query_text: str, match_type: str = "fuzzy", limit: int = 10) -> str:
        """Search classes by label/definition. match_type: exact, fuzzy, semantic."""
        results = query.search_classes(query_text, match_type, limit)
        return ToolResponse(success=True, data=results).model_dump_json()

    @mcp.tool()
    def get_hierarchy(root_label: str = "", depth: int = -1) -> str:
        """Return the ontology class tree."""
        tree = query.get_hierarchy(
            root_label=root_label or None,
            depth=depth if depth >= 0 else None,
        )
        return ToolResponse(success=True, data=tree).model_dump_json()

    @mcp.tool()
    def get_children(class_iri: str = "", label: str = "") -> str:
        """Return direct subclasses of a class."""
        children = query.get_children(iri=class_iri or None, label=label or None)
        return ToolResponse(success=True, data=children).model_dump_json()

    @mcp.tool()
    def get_ancestors(class_iri: str = "", label: str = "") -> str:
        """Return ancestor path from a class to root."""
        ancestors = query.get_ancestors(iri=class_iri or None, label=label or None)
        return ToolResponse(success=True, data=ancestors).model_dump_json()

    @mcp.tool()
    def find_similar(label: str, definition: str = "", threshold: float = 0.7) -> str:
        """Find near-duplicate classes using token-level Jaccard similarity."""
        results = query.find_similar(label, definition, threshold)
        return ToolResponse(success=True, data=results).model_dump_json()

    @mcp.tool()
    def list_properties(class_iri: str = "", label: str = "") -> str:
        """List all properties where this class is in the domain."""
        props = query.list_properties(iri=class_iri or None, label=label or None)
        return ToolResponse(success=True, data=props).model_dump_json()

    @mcp.tool()
    def validate_ontology() -> str:
        """Check ontology consistency, find orphans and missing labels."""
        report = query.validate_ontology()
        return ToolResponse(success=True, data=report).model_dump_json()

    @mcp.tool()
    def get_stats() -> str:
        """Return ontology statistics: class count, depth, sources, properties."""
        stats = query.get_stats()
        return ToolResponse(success=True, data=stats).model_dump_json()

    # --- Export tools ---

    @mcp.tool()
    def export_owl(format: str = "turtle", output_path: str = "") -> str:
        """Export ontology to OWL file. Formats: turtle, rdfxml, ntriples, jsonld."""
        if not output_path:
            output_path = os.path.join(os.path.dirname(__file__), "data", f"ontology.{'ttl' if format == 'turtle' else format}")
        path = export.export_owl(format, output_path)
        return ToolResponse(success=True, data={"path": path}).model_dump_json()

    @mcp.tool()
    def export_catalog(format: str = "markdown", output_path: str = "") -> str:
        """Export human-readable catalog. Formats: markdown, json, yaml."""
        if not output_path:
            ext = {"markdown": "md", "json": "json", "yaml": "yaml"}[format]
            output_path = os.path.join(os.path.dirname(__file__), "data", f"catalog.{ext}")
        path = export.export_catalog(format, output_path)
        return ToolResponse(success=True, data={"path": path}).model_dump_json()

    return mcp


# Entry point for MCP
if __name__ == "__main__":
    server = create_server()
    server.run()
```

- [ ] **Step 4: Run all tests**

Run: `cd ontology-builder-mcp && pytest tests/ -v`
Expected: All tests PASS (schemas + store + query + export + server)

- [ ] **Step 5: Commit**

```bash
git add ontology-builder-mcp/server.py ontology-builder-mcp/tests/test_server.py
git commit -m "feat: wire up FastMCP server with Phase 1 tools (Store, Query, Export)"
```

---

## Task 6: External Cross-Reference Engine (BioPortal + OLS4)

**Files:**
- Create: `ontology-builder-mcp/engine/xref.py`
- Create: `ontology-builder-mcp/tests/test_xref.py`

- [ ] **Step 1: Write tests with mocked HTTP**

```python
# ontology-builder-mcp/tests/test_xref.py
import pytest
import json
from unittest.mock import AsyncMock, patch, MagicMock
from engine.xref import XrefEngine


@pytest.fixture
def xref():
    return XrefEngine(
        bioportal_api_key="test_key",
        bioportal_base_url="https://data.bioontology.org",
        ols_base_url="https://www.ebi.ac.uk/ols4/api",
        cache_ttl_days=7,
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
    # Verify prefetch creates cache entries for multiple labels
    with patch.object(xref, "_fetch_bioportal", return_value=[]) as mock_fetch:
        xref.prefetch(labels=["PM25", "temperature", "precipitation"], ontologies=["ENVO"])
        assert mock_fetch.call_count == 3


def test_bioportal_retry_on_429(xref):
    """Verify retry logic when BioPortal returns 429 rate limit."""
    mock_response_429 = MagicMock()
    mock_response_429.status_code = 429
    mock_response_200 = MagicMock()
    mock_response_200.status_code = 200
    mock_response_200.json.return_value = {"collection": []}

    with patch("httpx.get", side_effect=[mock_response_429, mock_response_200]) as mock_get:
        results = xref._fetch_bioportal("test_query")
        assert mock_get.call_count == 2
        assert results == []


def test_bioportal_gives_up_after_3_retries(xref):
    """After 3 failures (5xx), return empty list instead of raising."""
    mock_responses = [MagicMock(status_code=500) for _ in range(3)]

    with patch("httpx.get", side_effect=mock_responses) as mock_get:
        results = xref._fetch_bioportal("test_query")
        assert results == []
        assert mock_get.call_count == 3  # all 3 attempts exhausted
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd ontology-builder-mcp && pytest tests/test_xref.py -v`
Expected: FAIL

- [ ] **Step 3: Implement XrefEngine**

```python
# ontology-builder-mcp/engine/xref.py
from __future__ import annotations
import hashlib
import json
import os
import sqlite3
import time
from datetime import datetime, timezone
import httpx


class XrefEngine:
    """Cross-reference engine for BioPortal and OLS4 ontology lookups with caching."""

    def __init__(
        self,
        bioportal_api_key: str = "",
        bioportal_base_url: str = "https://data.bioontology.org",
        ols_base_url: str = "https://www.ebi.ac.uk/ols4/api",
        cache_ttl_days: int = 7,
        cache_db_path: str | None = None,
    ):
        self.bioportal_api_key = bioportal_api_key or os.environ.get("BIOPORTAL_API_KEY", "")
        self.bioportal_base_url = bioportal_base_url
        self.ols_base_url = ols_base_url
        self.cache_ttl_seconds = cache_ttl_days * 86400

        if cache_db_path is None:
            cache_db_path = os.path.join(os.path.dirname(__file__), "..", "data", "xref_cache.sqlite3")
        self._db = sqlite3.connect(cache_db_path)
        self._init_cache_table()

    def _init_cache_table(self):
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS xref_cache (
                key TEXT PRIMARY KEY,
                data TEXT NOT NULL,
                created_at REAL NOT NULL
            )
        """)
        self._db.commit()

    def _cache_key(self, source: str, query: str, ontologies: str) -> str:
        raw = f"{source}:{query}:{ontologies}"
        return hashlib.md5(raw.encode()).hexdigest()

    def _cache_get(self, key: str) -> list[dict] | None:
        row = self._db.execute(
            "SELECT data, created_at FROM xref_cache WHERE key = ?", (key,)
        ).fetchone()
        if row is None:
            return None
        data, created_at = row
        if time.time() - created_at > self.cache_ttl_seconds:
            self._db.execute("DELETE FROM xref_cache WHERE key = ?", (key,))
            self._db.commit()
            return None
        return json.loads(data)

    def _cache_put(self, key: str, data: list[dict]) -> None:
        self._db.execute(
            "INSERT OR REPLACE INTO xref_cache (key, data, created_at) VALUES (?, ?, ?)",
            (key, json.dumps(data), time.time()),
        )
        self._db.commit()

    def lookup_bioportal(
        self,
        query: str,
        ontologies: list[str] | None = None,
        limit: int = 10,
    ) -> list[dict]:
        """Search BioPortal for matching classes."""
        onto_str = ",".join(ontologies) if ontologies else ""
        cache_key = self._cache_key("bioportal", query, onto_str)
        cached = self._cache_get(cache_key)
        if cached is not None:
            return cached[:limit]

        results = self._fetch_bioportal(query, ontologies, limit)
        self._cache_put(cache_key, results)
        return results[:limit]

    def _fetch_bioportal(
        self,
        query: str,
        ontologies: list[str] | None = None,
        limit: int = 10,
    ) -> list[dict]:
        """Fetch from BioPortal REST API with retry."""
        params = {"q": query, "pagesize": limit}
        if ontologies:
            params["ontologies"] = ",".join(ontologies)

        headers = {}
        if self.bioportal_api_key:
            headers["Authorization"] = f"apikey token={self.bioportal_api_key}"

        for attempt in range(3):
            try:
                resp = httpx.get(
                    f"{self.bioportal_base_url}/search",
                    params=params,
                    headers=headers,
                    timeout=30.0,
                )
                if resp.status_code == 200:
                    return self._parse_bioportal_results(resp.json())
                if resp.status_code == 429 or resp.status_code >= 500:
                    time.sleep(2 ** attempt)
                    continue
                return []  # 4xx client errors (not 429) are not retried
            except httpx.RequestError:
                time.sleep(2 ** attempt)

        return []

    def lookup_ols(
        self,
        query: str,
        ontologies: list[str] | None = None,
        limit: int = 10,
    ) -> list[dict]:
        """Search OLS4 for matching classes."""
        onto_str = ",".join(ontologies) if ontologies else ""
        cache_key = self._cache_key("ols", query, onto_str)
        cached = self._cache_get(cache_key)
        if cached is not None:
            return cached[:limit]

        results = self._fetch_ols(query, ontologies, limit)
        self._cache_put(cache_key, results)
        return results[:limit]

    def _fetch_ols(
        self,
        query: str,
        ontologies: list[str] | None = None,
        limit: int = 10,
    ) -> list[dict]:
        """Fetch from OLS4 REST API with retry."""
        params = {"q": query, "rows": limit}
        if ontologies:
            params["ontology"] = ",".join(o.lower() for o in ontologies)

        for attempt in range(3):
            try:
                resp = httpx.get(
                    f"{self.ols_base_url}/search",
                    params=params,
                    timeout=30.0,
                )
                if resp.status_code == 200:
                    return self._parse_ols_results(resp.json())
                if resp.status_code == 429:
                    time.sleep(2 ** attempt)
                    continue
                return []
            except httpx.RequestError:
                time.sleep(2 ** attempt)

        return []

    def get_external_class(self, iri: str, source: str = "bioportal") -> dict | None:
        """Fetch full details of an external class by IRI."""
        cache_key = self._cache_key(f"{source}_detail", iri, "")
        cached = self._cache_get(cache_key)
        if cached is not None:
            return cached[0] if cached else None

        if source == "bioportal":
            result = self._fetch_bioportal_class(iri)
        else:
            result = self._fetch_ols_class(iri)

        if result:
            self._cache_put(cache_key, [result])
        return result

    def _fetch_bioportal_class(self, iri: str) -> dict | None:
        """Fetch a specific class from BioPortal by IRI."""
        headers = {}
        if self.bioportal_api_key:
            headers["Authorization"] = f"apikey token={self.bioportal_api_key}"

        try:
            # URL-encode the IRI for BioPortal
            import urllib.parse
            encoded_iri = urllib.parse.quote(iri, safe="")
            # We need to know which ontology — try search first
            resp = httpx.get(
                f"{self.bioportal_base_url}/search",
                params={"q": iri, "require_exact_match": "true"},
                headers=headers,
                timeout=30.0,
            )
            if resp.status_code == 200:
                results = self._parse_bioportal_results(resp.json())
                return results[0] if results else None
        except httpx.RequestError:
            pass
        return None

    def _fetch_ols_class(self, iri: str) -> dict | None:
        """Fetch a specific class from OLS4 by IRI."""
        try:
            import urllib.parse
            encoded = urllib.parse.quote_plus(urllib.parse.quote_plus(iri))
            resp = httpx.get(
                f"{self.ols_base_url}/terms/{encoded}",
                timeout=30.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "iri": data.get("iri", iri),
                    "label": data.get("label", ""),
                    "definition": data.get("description", [""])[0] if data.get("description") else "",
                    "source_ontology": data.get("ontology_name", ""),
                }
        except httpx.RequestError:
            pass
        return None

    def prefetch(self, labels: list[str], ontologies: list[str] | None = None) -> int:
        """Batch pre-fetch BioPortal results for all labels. Returns count of cached results."""
        cached_count = 0
        for label in labels:
            results = self._fetch_bioportal(label, ontologies)
            onto_str = ",".join(ontologies) if ontologies else ""
            cache_key = self._cache_key("bioportal", label, onto_str)
            self._cache_put(cache_key, results)
            cached_count += len(results)
            time.sleep(0.07)  # Rate limit: ~14 req/s (BioPortal free tier max is 15)
        return cached_count

    @staticmethod
    def _parse_bioportal_results(raw: dict) -> list[dict]:
        """Parse BioPortal search API response into standard format."""
        results = []
        collection = raw.get("collection", [])
        for item in collection:
            results.append({
                "iri": item.get("@id", ""),
                "label": item.get("prefLabel", ""),
                "definition": item.get("definition", [""])[0] if item.get("definition") else "",
                "source_ontology": item.get("links", {}).get("ontology", "").split("/")[-1],
            })
        return results

    @staticmethod
    def _parse_ols_results(raw: dict) -> list[dict]:
        """Parse OLS4 search API response into standard format."""
        results = []
        terms = raw.get("_embedded", {}).get("terms", [])
        for term in terms:
            results.append({
                "iri": term.get("iri", ""),
                "label": term.get("label", ""),
                "definition": term.get("description", [""])[0] if term.get("description") else "",
                "source_ontology": term.get("ontology_name", ""),
            })
        return results
```

- [ ] **Step 4: Run tests**

Run: `cd ontology-builder-mcp && pytest tests/test_xref.py -v`
Expected: All 5 tests PASS

- [ ] **Step 5: Wire xref tools into server.py**

Add to `server.py`'s `create_server()` function, after the export tools section:

```python
    # --- External Cross-Reference tools ---
    import yaml
    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    config = {}
    if os.path.exists(config_path):
        with open(config_path) as f:
            config = yaml.safe_load(f)

    from engine.xref import XrefEngine
    xref = XrefEngine(
        bioportal_api_key=config.get("bioportal_api_key", ""),
        bioportal_base_url=config.get("bioportal_base_url", "https://data.bioontology.org"),
        ols_base_url=config.get("ols_base_url", "https://www.ebi.ac.uk/ols4/api"),
        cache_ttl_days=config.get("cache_ttl_days", 7),
    )

    @mcp.tool()
    def lookup_bioportal(query_text: str, ontologies: str = "", limit: int = 10) -> str:
        """Search BioPortal for matching ontology classes."""
        onto_list = [o.strip() for o in ontologies.split(",") if o.strip()] if ontologies else None
        results = xref.lookup_bioportal(query_text, onto_list, limit)
        return ToolResponse(success=True, data=results).model_dump_json()

    @mcp.tool()
    def lookup_ols(query_text: str, ontologies: str = "", limit: int = 10) -> str:
        """Search OLS4 for matching ontology classes."""
        onto_list = [o.strip() for o in ontologies.split(",") if o.strip()] if ontologies else None
        results = xref.lookup_ols(query_text, onto_list, limit)
        return ToolResponse(success=True, data=results).model_dump_json()

    @mcp.tool()
    def get_external_class(iri: str, source: str = "bioportal") -> str:
        """Fetch full details of an external ontology class by IRI."""
        result = xref.get_external_class(iri, source)
        if result is None:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="External class not found")).model_dump_json()
        return ToolResponse(success=True, data=result).model_dump_json()

    @mcp.tool()
    def import_external_class(iri: str, source: str = "bioportal", parent_iri: str = "", link_type: str = "equivalent", annotations: str = "{}") -> str:
        """Import an external class into the local ontology. link_type: 'equivalent' (owl:equivalentClass) or 'related' (rdfs:seeAlso)."""
        ext = xref.get_external_class(iri, source)
        if ext is None:
            return ToolResponse(success=False, error=ToolError(code="EXTERNAL_API_ERROR", message="Could not fetch external class")).model_dump_json()

        annots = json.loads(annotations) if annotations else {}

        local_iri = store.create_class(
            label=ext["label"],
            definition=ext.get("definition", ""),
            parent_iri=parent_iri or None,
            source=ext.get("source_ontology", source),
            original_name=ext["label"],
            annotations=annots,
        )
        if local_iri is None:
            return ToolResponse(success=False, error=ToolError(code="DUPLICATE", message=f"Class '{ext['label']}' already exists")).model_dump_json()

        # Add proper OWL axiom (not string annotation)
        if link_type == "equivalent":
            store.add_equivalence(local_iri, iri)
        else:
            store.add_see_also(local_iri, iri)

        return ToolResponse(success=True, data={"iri": local_iri, "external_iri": iri, "link_type": link_type}).model_dump_json()

    @mcp.tool()
    def prefetch_xref(labels: str, ontologies: str = "") -> str:
        """Batch pre-fetch BioPortal results for all labels (comma-separated) to warm cache."""
        label_list = [l.strip() for l in labels.split(",") if l.strip()]
        onto_list = [o.strip() for o in ontologies.split(",") if o.strip()] if ontologies else None
        count = xref.prefetch(label_list, onto_list)
        return ToolResponse(success=True, data={"cached_results": count, "labels_processed": len(label_list)}).model_dump_json()
```

- [ ] **Step 6: Run all tests**

Run: `cd ontology-builder-mcp && pytest tests/ -v`
Expected: All tests PASS

- [ ] **Step 7: Commit**

```bash
git add ontology-builder-mcp/engine/xref.py ontology-builder-mcp/tests/test_xref.py ontology-builder-mcp/server.py
git commit -m "feat: implement XrefEngine with BioPortal/OLS4 clients, caching, and MCP tools"
```

---

## Task 7: Merge & Diff Engine

**Files:**
- Create: `ontology-builder-mcp/engine/merge.py`
- Create: `ontology-builder-mcp/tests/test_merge.py`

- [ ] **Step 1: Write failing tests**

```python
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
    # FinePM should no longer exist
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
    """Test diff between two ontology snapshots."""
    from engine.export import ExportEngine
    export = ExportEngine(store.onto, store)

    # Save current state as version A
    path_a = str(tmp_path / "onto_a.rdf")
    export.export_owl("rdfxml", path_a)

    # Add a new class
    store.create_class(label="Ozone", definition="Ground-level ozone",
                       parent_iri=store.onto["AirQuality"].iri)

    # Save as version B
    path_b = str(tmp_path / "onto_b.rdf")
    export.export_owl("rdfxml", path_b)

    diff = merge.diff_ontologies(path_a, path_b)
    assert "Ozone" in diff["added"]
    assert len(diff["removed"]) == 0
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd ontology-builder-mcp && pytest tests/test_merge.py -v`
Expected: FAIL

- [ ] **Step 3: Implement MergeEngine**

```python
# ontology-builder-mcp/engine/merge.py
from __future__ import annotations
from owlready2 import Thing
import owlready2


class MergeEngine:
    """Merge, diff, and batch import operations on the ontology."""

    def __init__(self, onto, store):
        self.onto = onto
        self.store = store

    def propose_merge(self, class_iri_a: str, class_iri_b: str) -> dict | None:
        """Preview what merging two classes would look like."""
        cls_a = self.store.get_class(iri=class_iri_a)
        cls_b = self.store.get_class(iri=class_iri_b)
        if not cls_a or not cls_b:
            return None

        return {
            "merged_label": cls_a["label"],  # keep A's label by default
            "merged_definition": cls_a["definition"],
            "alternative_label": cls_b["label"],
            "alternative_definition": cls_b["definition"],
            "combined_annotations": {
                **cls_a.get("annotations", {}),
                **cls_b.get("annotations", {}),
            },
            "class_a_iri": class_iri_a,
            "class_b_iri": class_iri_b,
        }

    def execute_merge(self, class_iri_a: str, class_iri_b: str, keep: str = "a") -> str | None:
        """Merge two classes. keep='a' keeps A, 'b' keeps B. Returns surviving IRI."""
        if keep == "a":
            survivor_iri, victim_iri = class_iri_a, class_iri_b
        else:
            survivor_iri, victim_iri = class_iri_b, class_iri_a

        victim_name = self.store._local_name(victim_iri)
        survivor_name = self.store._local_name(survivor_iri)

        victim_cls = self.onto[victim_name]
        survivor_cls = self.onto[survivor_name]

        if not victim_cls or not survivor_cls:
            return None

        with self.onto:
            # Move victim's children to survivor
            for child in list(victim_cls.subclasses()):
                child.is_a = [survivor_cls if p == victim_cls else p for p in child.is_a]

            # Add victim's label as altLabel on survivor
            victim_label = victim_cls.label[0] if victim_cls.label else victim_name
            self.store.add_annotation(survivor_iri, "skos:altLabel", victim_label)

            # Destroy victim
            owlready2.destroy_entity(victim_cls)

        return survivor_iri

    def diff_ontologies(self, path_a: str, path_b: str) -> dict:
        """Compare two OWL files. Returns added/removed/modified classes."""
        from owlready2 import get_ontology

        onto_a = get_ontology(f"file://{path_a}").load()
        onto_b = get_ontology(f"file://{path_b}").load()

        classes_a = {cls.name for cls in onto_a.classes()}
        classes_b = {cls.name for cls in onto_b.classes()}

        return {
            "added": list(classes_b - classes_a),
            "removed": list(classes_a - classes_b),
            "unchanged": list(classes_a & classes_b),
        }

    def import_batch(self, variables: list[dict]) -> dict:
        """Batch import variables. Returns created, skipped duplicates, and conflicts."""
        created = []
        skipped_duplicates = []
        conflicts = []

        for var in variables:
            label = var["label"]
            existing = self.store.get_class(label=label)

            if existing:
                skipped_duplicates.append({"label": label, "existing_iri": existing["iri"]})
                continue

            parent_iri = None
            if var.get("parent_label"):
                parent = self.store.get_class(label=var["parent_label"])
                if parent:
                    parent_iri = parent["iri"]

            iri = self.store.create_class(
                label=label,
                definition=var.get("definition", ""),
                parent_iri=parent_iri,
                source=var.get("source"),
                original_name=var.get("original_name", label),
            )
            if iri:
                created.append({"label": label, "iri": iri})

        return {
            "created": created,
            "skipped_duplicates": skipped_duplicates,
            "conflicts": conflicts,
        }
```

- [ ] **Step 4: Run tests**

Run: `cd ontology-builder-mcp && pytest tests/test_merge.py -v`
Expected: All 3 tests PASS

- [ ] **Step 5: Wire merge tools and get_provenance into server.py**

Add to `server.py`'s `create_server()` function, after the xref tools section:

```python
    # --- Merge & Diff tools ---
    from engine.merge import MergeEngine
    merge_engine = MergeEngine(onto, store)

    @mcp.tool()
    def propose_merge(class_iri_a: str, class_iri_b: str) -> str:
        """Preview what merging two classes would look like."""
        preview = merge_engine.propose_merge(class_iri_a, class_iri_b)
        if preview is None:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="One or both classes not found")).model_dump_json()
        return ToolResponse(success=True, data=preview).model_dump_json()

    @mcp.tool()
    def execute_merge(class_iri_a: str, class_iri_b: str, keep: str = "a") -> str:
        """Merge two classes. keep='a' or 'b' to choose survivor."""
        result = merge_engine.execute_merge(class_iri_a, class_iri_b, keep)
        if result is None:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="One or both classes not found")).model_dump_json()
        return ToolResponse(success=True, data={"merged_iri": result}).model_dump_json()

    @mcp.tool()
    def diff_ontologies(path_a: str, path_b: str) -> str:
        """Compare two OWL files and return added/removed/unchanged classes."""
        try:
            diff = merge_engine.diff_ontologies(path_a, path_b)
            return ToolResponse(success=True, data=diff).model_dump_json()
        except Exception as e:
            return ToolResponse(success=False, error=ToolError(code="PERSISTENCE_ERROR", message=str(e))).model_dump_json()

    @mcp.tool()
    def import_batch(variables: str) -> str:
        """Batch import variables (JSON array). Returns created, skipped duplicates, and conflicts."""
        var_list = json.loads(variables)
        result = merge_engine.import_batch(var_list)
        return ToolResponse(success=True, data=result).model_dump_json()

    # --- Provenance tool ---

    @mcp.tool()
    def get_provenance(class_iri: str) -> str:
        """Get provenance information for a class: creator, source, date, cross-references, approval."""
        cls_data = store.get_class(iri=class_iri)
        if cls_data is None:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class not found")).model_dump_json()
        annots = cls_data.get("annotations", {})
        provenance = {
            "iri": cls_data["iri"],
            "label": cls_data["label"],
            "source": annots.get("dcterms:source"),
            "created": annots.get("dcterms:created"),
            "original_name": annots.get("spaceo:originalName"),
            "confidence": annots.get("spaceo:confidence"),
            "approval_method": annots.get("spaceo:approvalMethod"),
            "equivalent_classes": annots.get("owl:equivalentClass", []),
        }
        return ToolResponse(success=True, data=provenance).model_dump_json()
```

- [ ] **Step 6: Run all tests**

Run: `cd ontology-builder-mcp && pytest tests/ -v`
Expected: All tests PASS

- [ ] **Step 7: Commit**

```bash
git add ontology-builder-mcp/engine/merge.py ontology-builder-mcp/tests/test_merge.py ontology-builder-mcp/server.py
git commit -m "feat: implement MergeEngine with merge, diff, and batch import"
```

---

## Task 8: Claude Code Skills — Parser Skills

**Files:**
- Create: `.claude/skills/parse-tabular.md`
- Create: `.claude/skills/parse-pdf.md`
- Create: `.claude/skills/parse-netcdf-meta.md`
- Create: `.claude/skills/parse-web.md`

- [ ] **Step 1: Write parse-tabular skill**

```markdown
# Parse Tabular Skill

## Purpose
Parse CSV and Excel data dictionaries with clear column structure into Variable Extraction Records.

## Strategy
Deterministic parsing. Read the file using openpyxl (Excel) or csv (CSV).
Map column headers to Variable Extraction Record fields.

## Instructions

1. Read the file. For Excel, identify the worksheet containing variable definitions (look for sheets named "Variable Lookup", "Data Dictionary", "Codebook", or sheets with columns like "Field", "Variable", "Name").

2. Identify the header row. Map column names to record fields:
   - "Field", "Variable", "Name", "Variable Name" → original_name
   - "LongName", "Label", "Long Name" → description (if no Description column)
   - "Description", "Definition" → description
   - "Unit", "Units" → unit
   - "Type", "Data Type" → data_type

3. For each data row, create a VariableExtractionRecord:
   - confidence: 1.0 (deterministic)
   - source_format: "excel" or "csv"
   - source_dataset: provided by orchestrator
   - If a required field (original_name, description) is missing: confidence = 0.0, skip the row

4. Return an ExtractionResult with status "success" if >0 variables extracted, "failed" if 0.

## Available Tools
- Bash (for running Python scripts with openpyxl)
- Read (for inspecting file contents)

## Output Format
JSON matching the ExtractionResult schema defined in models/schemas.py.
```

- [ ] **Step 2: Write parse-pdf skill**

```markdown
# Parse PDF Skill

## Purpose
Extract variable definitions from PDF data dictionaries and codebooks.

## Strategy
LLM-native. Read the PDF using Claude's built-in PDF reader.
Extract structured variable metadata from tables and prose.

## Instructions

1. Read the PDF file. Scan for:
   - Tables containing variable names, descriptions, units
   - Sections titled "Variables", "Data Dictionary", "Codebook", "Fields"
   - Structured lists of variable definitions

2. For each variable found, create a VariableExtractionRecord:
   - confidence: estimate based on clarity of extraction
     - Clear table with labeled columns → 0.9-1.0
     - Structured list → 0.7-0.9
     - Extracted from prose → 0.5-0.7
   - raw_context: include surrounding text for disambiguation

3. If the PDF has no extractable text (scanned image), return ExtractionResult with status "failed" and a note explaining the issue.

4. Return ExtractionResult with all extracted variables.

## Important
- V1 only supports text-extractable PDFs
- When uncertain about a variable's unit or type, set to null rather than guessing
- Include raw_context so the Normalizer has additional information

## Available Tools
- Read (for PDF files — Claude can read PDFs natively)

## Output Format
JSON matching the ExtractionResult schema.
```

- [ ] **Step 3: Write parse-netcdf-meta skill**

```markdown
# Parse NetCDF Metadata Skill

## Purpose
Extract variable metadata from NetCDF CF attributes and FGDC XML metadata files.

## Strategy
Deterministic for structured fields. Use Python scripts to read NetCDF attributes and XML.
Claude enriches terse descriptions with domain knowledge.

## Instructions

1. For NetCDF files (.nc): Run a Python script using netCDF4 or xarray to extract:
   - Variable names (excluding coordinate variables like lat, lon, time)
   - CF attributes: long_name, units, _FillValue, standard_name
   - Global attributes: title, source, references

2. For FGDC XML metadata (.xml): Parse using Python's xml.etree to extract:
   - Entity and attribute information
   - Spatial domain (bounding coordinates, resolution)
   - Temporal coverage

3. For each variable, create a VariableExtractionRecord:
   - original_name: NetCDF variable name
   - description: CF long_name or standard_name. If terse (< 5 words), enrich with domain knowledge.
   - unit: CF units attribute
   - confidence: 1.0 for fields read directly from attributes

4. When multiple metadata sources exist for the same dataset (e.g., NetCDF + XML), merge them:
   - NetCDF attributes are primary
   - XML metadata fills gaps (spatial extent, temporal coverage)

## Available Tools
- Bash (for running Python scripts with netCDF4/xarray/xml.etree)
- Read (for inspecting XML files)

## Output Format
JSON matching the ExtractionResult schema.
```

- [ ] **Step 4: Write parse-web skill**

```markdown
# Parse Web Skill

## Purpose
Extract variable metadata from web documentation pages and REST API endpoints.

## Strategy
Hybrid. Fetch web content, then Claude extracts structured data.

## Instructions

1. For REST API endpoints (e.g., ArcGIS REST):
   - Fetch the endpoint URL
   - Parse the JSON/HTML response for field definitions
   - Extract: field name, alias/description, data type, string length

2. For web documentation pages:
   - Fetch the page content
   - Identify variable tables, definition lists, or structured descriptions
   - Extract variable metadata

3. For each variable, create a VariableExtractionRecord:
   - confidence: 0.8-1.0 for structured API responses, 0.6-0.8 for web page extraction
   - raw_context: include relevant surrounding text

4. Filter out administrative/system fields:
   - Skip: OBJECTID, Shape, Shape_Length, Shape_Area, geometry fields
   - Skip: fields that are clearly identifiers only (FIPS codes) unless they have analytical meaning

## Available Tools
- WebFetch (for fetching web pages)
- Bash (for curl/API calls if needed)

## Output Format
JSON matching the ExtractionResult schema.
```

- [ ] **Step 5: Commit**

```bash
git add .claude/skills/parse-*.md
git commit -m "feat: add parser skills (tabular, PDF, NetCDF metadata, web)"
```

---

## Task 9: Claude Code Skills — Normalizer, Alignment, Generator

**Files:**
- Create: `.claude/skills/normalizer.md`
- Create: `.claude/skills/alignment.md`
- Create: `.claude/skills/generator.md`

- [ ] **Step 1: Write normalizer skill**

```markdown
# Normalizer Skill

## Purpose
Standardize Variable Extraction Records to canonical value sets for units, data types, spatial resolution, and temporal resolution.

## Canonical Value Sets

### Units (UCUM where applicable)
- "ug/m3", "micrograms per cubic meter" → "ug.m-3"
- "mm", "millimeters" → "mm"
- "percent", "%" → "%"
- "count", "number" → "{count}"
- "degrees celsius", "°C" → "Cel"
- "hPa" → "hPa"
- "W/m2" → "W.m-2"
- "dBA" → "dB(A)"
- "meters" → "m"
- "dimensionless" → "1"

### Spatial Resolution
Canonical values: point, grid_250m, grid_500m, grid_800m, grid_1km, grid_4km, census_block_group, census_tract, zcta5, county, state, national, global

Common mappings:
- "block group", "BG", "census block group" → census_block_group
- "tract", "census tract" → census_tract
- "~1 km", "0.01 degree" → grid_1km
- "800m" → grid_800m
- "250m" → grid_250m
- "~500m" → grid_500m
- "county" → county
- "global" → global

### Temporal Resolution
Canonical values: sub_daily, daily, biweekly, monthly, annual, multi_year, static

Common mappings:
- "daily", "day" → daily
- "biweekly", "16-day" → biweekly
- "monthly", "month" → monthly
- "annual", "yearly", "year" → annual
- "static", "one-time" → static

### Data Types
Canonical values: integer, float, string, boolean, categorical

Common mappings:
- "Double", "Real", "Float32" → float
- "Integer", "Int", "OID" → integer
- "String", "Text", "Char" → string

## Instructions

1. For each VariableExtractionRecord:
   - Normalize unit to UCUM. If no standard mapping, keep original with a note.
   - Normalize spatial_resolution to canonical enum. If unclear, use Claude's judgment.
   - Normalize temporal_resolution to canonical enum.
   - Normalize data_type to canonical enum.
   - If description is terse (< 10 words), enrich using domain knowledge about the source dataset.

2. Output: same VariableExtractionRecord schema with standardized values.

## Output Format
JSON list of normalized VariableExtractionRecords.
```

- [ ] **Step 2: Write alignment skill**

```markdown
# Alignment Skill

## Purpose
Cross-reference normalized variables against the current ontology and external ontologies (BioPortal, OLS) to decide: reuse, extend, create, or merge.

## Available MCP Tools
- search_classes, find_similar (search current ontology)
- lookup_bioportal, lookup_ols, get_external_class (search external ontologies)
- import_external_class, create_class, propose_merge (write operations)
- prefetch_xref (batch pre-fetch for cache warming)

## Input
A list of Normalized Variable Records (from the Normalizer skill).
The current autonomy mode: automatic, semi-interactive, or manual.

## Process

For EACH normalized variable:

### Step 1: Search current ontology
Call `search_classes` with the variable's label (exact match first, then fuzzy).
Call `find_similar` with label and definition.
If an exact or high-similarity match is found → action is MERGE or SKIP.

### Step 2: Search external ontologies
Call `lookup_bioportal` with the variable label, targeting ExO, ENVO, CHEBI, HHEAR.
Evaluate each result:
- Exact label match + similar definition → REUSE (import_external_class)
- Related parent concept found → EXTEND (create subclass under imported parent)
- No relevant match → CREATE (new class)

### Step 3: Decide action
For each variable, produce an alignment decision:
- **reuse**: Import external class as-is (owl:equivalentClass link)
- **extend**: Import external parent, create local subclass
- **create**: Create entirely new class, propose hierarchy placement
- **merge**: Near-duplicate exists locally, propose merge

### Step 4: Autonomy mode behavior
- **automatic**: Execute the decision immediately. Log to provenance.
- **semi-interactive**: If the decision involves creating a new top-level group or resolving ambiguity (multiple external matches with similar scores), PAUSE and present:
  ```
  Variable: [name]
  Proposed action: [reuse/extend/create/merge]
  Evidence: [external matches found]
  Alternatives: [other options considered]
  Approve? (y/n/modify)
  ```
  For clear matches (single high-confidence external match), proceed without pausing.
- **manual**: PAUSE for every variable.

## Output
For each variable, an alignment decision:
```json
{
  "variable": "lapophalf",
  "action": "extend",
  "target_iri": "http://purl.obolibrary.org/obo/ExO_0000245",
  "proposed_parent": "ExO:food_environment",
  "proposed_label": "LowAccessPopulation_HalfMile",
  "evidence": ["BioPortal: ExO:0000245 food_environment (score: 0.65)"],
  "confidence": 0.85
}
```
```

- [ ] **Step 3: Write generator skill**

```markdown
# Generator Skill

## Purpose
Construct the OWL class hierarchy from aligned variables using MCP tools.

## Available MCP Tools
- create_class, create_property, add_annotation (create OWL entities)
- get_hierarchy, get_children (inspect current state)
- validate_ontology (check consistency)
- export_owl, export_catalog (produce output files)

## Input
A list of alignment decisions from the Alignment skill.

## Process

### Step 1: Group variables by domain
Analyze the alignment decisions and group variables into domains:
- Variables with the same external parent ontology → same domain
- Variables from the same data source with related descriptions → same domain
- Propose domain names: NaturalEnvironment, BuiltEnvironment, SocialEnvironment, etc.

### Step 2: Build hierarchy top-down
For each domain group:
1. Create or find the top-level domain class (e.g., NaturalEnvironment)
2. Create intermediate classes (e.g., AirQuality, Climate, FoodAccess)
3. Create leaf classes for individual variables

For each class created, set all required annotations:
- rdfs:label (canonical name)
- skos:definition (variable definition)
- dcterms:source (source dataset)
- dcterms:created (current date ISO 8601)
- spaceo:originalName (original variable name from dictionary)
- spaceo:confidence (extraction confidence)
- spaceo:approvalMethod (automatic/human_approved/human_modified)

### Step 3: Handle external imports
For variables with action "reuse":
- Call import_external_class to create local class with owl:equivalentClass link
For variables with action "extend":
- Import the parent, then create_class as subclass

### Step 4: Validate
After each domain batch:
- Call validate_ontology
- If errors: report and halt (orchestrator handles rollback)
- If warnings only: log and continue

### Step 5: Export
After all groups are processed:
- Call export_owl with format "turtle"
- Call export_catalog with format "markdown"

## Output
Summary of what was created:
- Number of classes created
- Number of external classes imported
- Number of domains
- Path to exported OWL file
- Path to exported catalog
```

- [ ] **Step 4: Commit**

```bash
git add .claude/skills/normalizer.md .claude/skills/alignment.md .claude/skills/generator.md
git commit -m "feat: add normalizer, alignment, and generator skills"
```

---

## Task 10: Claude Code Skills — Orchestrator

**Files:**
- Create: `.claude/skills/ontology-orchestrator.md`

- [ ] **Step 1: Write orchestrator skill**

```markdown
# Ontology Orchestrator Skill

## Purpose
Top-level entry point for building or extending an exposome ontology from data dictionaries. Manages the full pipeline: Parse → Normalize → Align → Generate.

## Workflows

### Workflow A: Build from Scratch
User provides a list of data dictionary files/URLs. No existing ontology.

1. Ask user for:
   - List of data dictionary files/URLs
   - Autonomy mode: automatic | semi-interactive | manual
2. For each data dictionary:
   a. Select the appropriate parser skill based on file format
   b. Run the parser to produce ExtractionResult
   c. Check: if status is "failed" or 0 variables → halt with error
   d. Filter variables by confidence threshold (reject < 0.5, flag 0.5-0.8)
   e. Run the Normalizer skill on accepted variables
   f. Call prefetch_xref with all variable labels to warm the BioPortal cache
   g. Run the Alignment skill on normalized variables
   h. Run the Generator skill to create OWL classes
3. After all sources processed:
   - Call validate_ontology for final consistency check
   - Call export_owl (turtle format)
   - Call export_catalog (markdown format)
   - Report summary: classes created, sources processed, external classes imported

### Workflow B: Extend Existing Ontology
User provides a new data dictionary and path to existing ontology.

1. Load existing ontology (the MCP server loads from its SQLite3 backend on start)
2. Ask user for the new data dictionary file/URL and autonomy mode
3. Run same pipeline as Workflow A steps 2a-2h
4. After processing:
   - Call diff_ontologies to show what changed
   - Call validate_ontology
   - Export updated ontology and catalog

## Parser Selection

| File Extension / Type | Parser Skill |
|---|---|
| .csv | parse-tabular |
| .xlsx, .xls | parse-tabular |
| .pdf | parse-pdf |
| .nc (NetCDF) | parse-netcdf-meta |
| .xml (FGDC metadata) | parse-netcdf-meta |
| URL (REST endpoint) | parse-web |
| URL (web page) | parse-web |

When a source has multiple formats (e.g., PRISM has PDF + XML), run both parsers and merge results (NetCDF/XML metadata enriches PDF-extracted variables).

## Autonomy Mode Behavior

At each decision point, the orchestrator checks the mode:
- **automatic**: proceed without pausing, log all decisions to provenance.jsonl
- **semi-interactive**: pause at grouping/hierarchy decisions and ambiguous alignments
- **manual**: pause after every variable

## Provenance Tracking

For automatic mode, write a JSONL file (provenance.jsonl) with one entry per decision:
```json
{"timestamp": "2026-03-18T10:30:00Z", "variable": "lapophalf", "action": "extend", "target": "ExO:0000245", "evidence": ["BioPortal match: 0.65"], "approved_by": "automatic"}
```

## Error Recovery

- If BioPortal/OLS is unavailable: log warning, proceed with local-only alignment
- If a parser fails: halt for that source, ask user whether to skip or retry
- If validation fails after a batch: the MCP server handles rollback, re-run alignment with error context

## Available MCP Tools
All tools from the ontology-builder MCP server: create_class, get_class, search_classes, find_similar, lookup_bioportal, lookup_ols, import_external_class, prefetch_xref, validate_ontology, export_owl, export_catalog, get_hierarchy, get_stats, diff_ontologies, etc.
```

- [ ] **Step 2: Commit**

```bash
git add .claude/skills/ontology-orchestrator.md
git commit -m "feat: add orchestrator skill with workflow A/B, autonomy modes, provenance"
```

---

## Task 11: MCP Server Configuration for Claude Code

**Files:**
- Modify: `.claude/settings.local.json`

- [ ] **Step 1: Register the MCP server in Claude Code settings**

Add the ontology-builder MCP server to the settings so Claude Code can access its tools:

```json
{
  "permissions": {
    "allow": [
      "Bash(obsidian:*)",
      "Bash(brew install:*)",
      "Bash(python3:*)",
      "Bash(pip3 install:*)",
      "WebSearch",
      "Bash(pip install:*)"
    ]
  },
  "mcpServers": {
    "ontology-builder": {
      "command": "python3",
      "args": ["server.py"],
      "cwd": "ontology-builder-mcp"
    }
  }
}
```

- [ ] **Step 2: Verify MCP server starts**

Run: `cd ontology-builder-mcp && python3 server.py`
Expected: Server starts without errors (Ctrl+C to stop)

- [ ] **Step 3: Commit**

```bash
git add .claude/settings.local.json
git commit -m "feat: register ontology-builder MCP server in Claude Code settings"
```

---

## Task 12: End-to-End Smoke Test with USDA FARA

**Files:**
- No new files — this is a validation task

- [ ] **Step 1: Download USDA FARA data dictionary**

Download the Food Access Research Atlas Excel file from the USDA ERS website. Place it in a test directory:

```bash
mkdir -p ontology-builder-mcp/test_data
# Download from: https://www.ers.usda.gov/data-products/food-access-research-atlas/download-the-data/
# Save as: ontology-builder-mcp/test_data/FoodAccessResearchAtlas.xlsx
```

- [ ] **Step 2: Run the orchestrator manually**

In Claude Code, invoke the ontology orchestrator:
1. Point it at the USDA FARA Excel file
2. Set mode to semi-interactive
3. Verify: parse-tabular extracts ~147 variables
4. Verify: normalizer standardizes resolutions to `census_tract`
5. Verify: alignment finds ExO:food_environment via BioPortal
6. Verify: generator creates OWL classes
7. Verify: export produces valid Turtle file and markdown catalog

- [ ] **Step 3: Validate OWL output**

```bash
cd ontology-builder-mcp && python3 -c "
from owlready2 import get_ontology
onto = get_ontology('file://data/ontology.ttl').load()
print(f'Classes: {len(list(onto.classes()))}')
for cls in list(onto.classes())[:10]:
    print(f'  {cls.label[0] if cls.label else cls.name}')
"
```
Expected: Shows classes including food access variables

- [ ] **Step 4: Validate markdown catalog**

```bash
head -50 ontology-builder-mcp/data/catalog.md
```
Expected: Shows formatted variable entries with source, definition, and provenance

- [ ] **Step 5: Commit test data reference (not the data file itself)**

```bash
echo "test_data/" >> ontology-builder-mcp/.gitignore
git add ontology-builder-mcp/.gitignore
git commit -m "chore: add .gitignore for test data files"
```

---

## Task 13: End-to-End Test — Extend with Second Source (PRISM)

**Files:**
- No new files — validation task

- [ ] **Step 1: Obtain PRISM documentation**

Download PRISM_datasets.pdf from `https://prism.oregonstate.edu/documents/PRISM_datasets.pdf` and optionally a sample FGDC XML metadata file.

```bash
# Save to: ontology-builder-mcp/test_data/PRISM_datasets.pdf
```

- [ ] **Step 2: Run orchestrator in extend mode**

In Claude Code:
1. Load the existing ontology (from USDA FARA run)
2. Point at PRISM PDF
3. Set mode to semi-interactive
4. Verify: parse-pdf extracts ~11 climate variables
5. Verify: alignment finds ENVO matches for precipitation, temperature
6. Verify: generator creates classes under NaturalEnvironment > Climate
7. Verify: diff_ontologies shows +11 classes, 0 conflicts

- [ ] **Step 3: Validate extended ontology**

```bash
cd ontology-builder-mcp && python3 -c "
from owlready2 import get_ontology
onto = get_ontology('file://data/ontology.ttl').load()
print(f'Total classes: {len(list(onto.classes()))}')
# Should be ~158 (147 FARA + 11 PRISM)
"
```

- [ ] **Step 4: Document results**

Note any issues encountered for iteration in the next development cycle.
