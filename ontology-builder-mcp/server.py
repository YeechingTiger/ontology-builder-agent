# ontology-builder-mcp/server.py
#
# 14 core tools mapped to the 6 cognitive operations of ontology engineering:
#   READ (3):      get_hierarchy, get_class, search_classes
#   EXTERNAL (1):  lookup_bioportal
#   BUILD (7):     create_class, create_property, add_annotation,
#                  add_restriction, add_disjoint, update_class, remove_class
#   VALIDATE (3):  validate_ontology, sparql_query, run_reasoner
#   EXPORT (2):    export_owl, export_catalog
#
# Removed 21 tools that were either:
#   - Putting reasoning in Python (evaluate_match) — Claude IS the evaluator
#   - Composable from core tools (import_batch = loop of create_class)
#   - Redundant (get_children = get_hierarchy with root param)
#   - Rarely needed (add_import, diff_ontologies)

from __future__ import annotations
import os
import json
from mcp.server.fastmcp import FastMCP
from owlready2 import get_ontology, default_world
from engine.store import OntologyStore
from engine.query import QueryEngine
from engine.export import ExportEngine
from engine.axiom import AxiomEngine
from engine.reasoner import ReasonerEngine
from engine.sparql import SparqlEngine
from models.schemas import ToolResponse, ToolError


def create_server(onto=None) -> FastMCP:
    """Create and configure the MCP server with 14 core ontology engineering tools."""
    mcp = FastMCP("ontology-builder")

    if onto is None:
        db_path = os.path.join(os.path.dirname(__file__), "data", "ontology.sqlite3")
        if os.path.exists(db_path):
            default_world.set_backend(filename=db_path)
        onto = get_ontology("http://spacescans.org/ontology/spaceo#")
        if not os.path.exists(db_path):
            with onto:
                pass

    store = OntologyStore(onto)
    query = QueryEngine(onto, store)
    export = ExportEngine(onto, store)
    axiom = AxiomEngine(onto, store)
    reasoner = ReasonerEngine(onto)
    sparql_engine = SparqlEngine(onto)

    # Load config for BioPortal
    import yaml as yaml_lib
    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    config = {}
    if os.path.exists(config_path):
        with open(config_path) as f:
            config = yaml_lib.safe_load(f)

    from engine.xref import XrefEngine
    xref = XrefEngine(
        bioportal_api_key=config.get("bioportal_api_key", ""),
        bioportal_base_url=config.get("bioportal_base_url", "https://data.bioontology.org"),
        ols_base_url=config.get("ols_base_url", "https://www.ebi.ac.uk/ols4/api"),
        cache_ttl_days=config.get("cache_ttl_days", 7),
    )

    # =====================================================================
    # READ — Understand current ontology state (3 tools)
    # =====================================================================

    @mcp.tool()
    def get_hierarchy(root_label: str = "", depth: int = -1) -> str:
        """See the ontology class tree. Optionally scope to a subtree by root_label."""
        tree = query.get_hierarchy(root_label=root_label or None, depth=depth if depth >= 0 else None)
        return ToolResponse(success=True, data=tree).model_dump_json()

    @mcp.tool()
    def get_class(iri: str = "", label: str = "") -> str:
        """Inspect one class in detail: definition, parent, annotations, restrictions."""
        result = store.get_class(iri=iri or None, label=label or None)
        if result is None:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class not found")).model_dump_json()
        return ToolResponse(success=True, data=result).model_dump_json()

    @mcp.tool()
    def search_classes(query_text: str, match_type: str = "fuzzy", limit: int = 10) -> str:
        """Find classes by label or definition. match_type: exact, fuzzy."""
        results = query.search_classes(query_text, match_type, limit)
        return ToolResponse(success=True, data=results).model_dump_json()

    # =====================================================================
    # EXTERNAL — Check what exists in other ontologies (1 tool)
    # =====================================================================

    @mcp.tool()
    def lookup_bioportal(query_text: str, ontologies: str = "", limit: int = 10) -> str:
        """Search BioPortal for matching ontology classes. Returns labels, definitions, IRIs for Claude to evaluate."""
        onto_list = [o.strip() for o in ontologies.split(",") if o.strip()] if ontologies else None
        results = xref.lookup_bioportal(query_text, onto_list, limit)
        return ToolResponse(success=True, data=results).model_dump_json()

    # =====================================================================
    # BUILD — Create and modify OWL structure (7 tools)
    # =====================================================================

    @mcp.tool()
    def create_class(label: str, definition: str, parent_iri: str = "", source: str = "", original_name: str = "", annotations: str = "{}") -> str:
        """Create a new OWL class with label, definition, optional parent and annotations."""
        try:
            annots = json.loads(annotations) if annotations else {}
        except ValueError as e:
            return ToolResponse(success=False, error=ToolError(code="VALIDATION_ERROR", message=f"Invalid JSON: {e}")).model_dump_json()
        iri = store.create_class(label=label, definition=definition, parent_iri=parent_iri or None, source=source or None, original_name=original_name or None, annotations=annots)
        if iri is None:
            return ToolResponse(success=False, error=ToolError(code="DUPLICATE", message=f"Class '{label}' already exists")).model_dump_json()
        return ToolResponse(success=True, data={"iri": iri}).model_dump_json()

    @mcp.tool()
    def create_property(label: str, domain_iri: str, range_type: str, property_type: str = "data") -> str:
        """Create a data or object property."""
        iri = store.create_property(label, domain_iri, range_type, property_type)
        if iri is None:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Domain class not found")).model_dump_json()
        return ToolResponse(success=True, data={"iri": iri}).model_dump_json()

    @mcp.tool()
    def add_annotation(class_iri: str, annotation_property: str, value: str) -> str:
        """Add or update an annotation on an existing class."""
        ok = store.add_annotation(class_iri, annotation_property, value)
        if not ok:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class not found")).model_dump_json()
        return ToolResponse(success=True, data={"class_iri": class_iri}).model_dump_json()

    @mcp.tool()
    def add_restriction(class_iri: str, property_label: str, restriction_type: str, filler_iri: str, cardinality: int = -1) -> str:
        """Add OWL restriction. restriction_type: some, all, exact, min, max."""
        card = cardinality if cardinality >= 0 else None
        ok = axiom.add_restriction(class_iri=class_iri, property_label=property_label, restriction_type=restriction_type, filler_iri_or_value=filler_iri, cardinality=card)
        if not ok:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class, property, or filler not found")).model_dump_json()
        return ToolResponse(success=True, data={"class_iri": class_iri, "restriction_type": restriction_type}).model_dump_json()

    @mcp.tool()
    def add_disjoint(class_iris: str) -> str:
        """Declare sibling classes mutually disjoint. class_iris: JSON array of IRIs."""
        try:
            iris = json.loads(class_iris)
        except ValueError as e:
            return ToolResponse(success=False, error=ToolError(code="VALIDATION_ERROR", message=f"Invalid JSON: {e}")).model_dump_json()
        ok = axiom.add_disjoint(iris)
        if not ok:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="One or more classes not found")).model_dump_json()
        return ToolResponse(success=True, data={"disjoint_classes": iris}).model_dump_json()

    @mcp.tool()
    def update_class(iri: str, fields_to_update: str = "{}") -> str:
        """Modify an existing class (change parent, definition, label)."""
        try:
            fields = json.loads(fields_to_update)
        except ValueError as e:
            return ToolResponse(success=False, error=ToolError(code="VALIDATION_ERROR", message=f"Invalid JSON: {e}")).model_dump_json()
        ok = store.update_class(iri, fields)
        if not ok:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class not found")).model_dump_json()
        return ToolResponse(success=True, data={"iri": iri}).model_dump_json()

    @mcp.tool()
    def remove_class(iri: str, cascade: bool = False) -> str:
        """Delete an OWL class. cascade=true removes subclasses too."""
        removed = store.remove_class(iri, cascade)
        if not removed:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class not found")).model_dump_json()
        return ToolResponse(success=True, data={"removed": removed}).model_dump_json()

    # =====================================================================
    # VALIDATE — Check correctness (3 tools)
    # =====================================================================

    @mcp.tool()
    def validate_ontology() -> str:
        """Structural check: find orphans, missing labels, missing definitions."""
        report = query.validate_ontology()
        return ToolResponse(success=True, data=report).model_dump_json()

    @mcp.tool()
    def sparql_query(query_str: str, format: str = "json") -> str:
        """Execute SPARQL SELECT/ASK. Pre-bound prefixes: spaceo, skos, dcterms, owl, rdfs."""
        try:
            result = sparql_engine.query(query_str, format)
            return ToolResponse(success=True, data=result).model_dump_json()
        except Exception as e:
            return ToolResponse(success=False, error=ToolError(code="VALIDATION_ERROR", message=str(e))).model_dump_json()

    @mcp.tool()
    def run_reasoner(infer_property_values: bool = True) -> str:
        """Run HermiT DL reasoner for consistency check. Requires Java."""
        result = reasoner.run(infer_property_values=infer_property_values)
        if "error" in result:
            return ToolResponse(success=False, error=ToolError(code="VALIDATION_ERROR", message=result["error"])).model_dump_json()
        return ToolResponse(success=True, data=result).model_dump_json()

    # =====================================================================
    # EXPORT — Ship the result (2 tools)
    # =====================================================================

    @mcp.tool()
    def export_owl(format: str = "turtle", output_path: str = "") -> str:
        """Serialize ontology to OWL file. Formats: turtle, rdfxml, ntriples, jsonld."""
        if not output_path:
            output_path = os.path.join(os.path.dirname(__file__), "data", f"ontology.{'ttl' if format == 'turtle' else format}")
        path = export.export_owl(format, output_path)
        return ToolResponse(success=True, data={"path": path}).model_dump_json()

    @mcp.tool()
    def export_catalog(format: str = "markdown", output_path: str = "") -> str:
        """Generate human-readable catalog. Formats: markdown, json, yaml."""
        if not output_path:
            ext = {"markdown": "md", "json": "json", "yaml": "yaml"}[format]
            output_path = os.path.join(os.path.dirname(__file__), "data", f"catalog.{ext}")
        path = export.export_catalog(format, output_path)
        return ToolResponse(success=True, data={"path": path}).model_dump_json()

    return mcp


if __name__ == "__main__":
    server = create_server()
    server.run()
