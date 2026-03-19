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
from engine.merge import MergeEngine
from engine.xref import XrefEngine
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
                pass

    store = OntologyStore(onto)
    query = QueryEngine(onto, store)
    export = ExportEngine(onto, store)

    # --- Store tools ---

    @mcp.tool()
    def create_class(label: str, definition: str, parent_iri: str = "", source: str = "", original_name: str = "", annotations: str = "{}") -> str:
        """Create a new OWL class with label, definition, and optional parent/annotations."""
        try:
            annots = json.loads(annotations) if annotations else {}
        except ValueError as e:
            return ToolResponse(success=False, error=ToolError(code="VALIDATION_ERROR", message=f"Invalid JSON: {e}")).model_dump_json()
        iri = store.create_class(label=label, definition=definition, parent_iri=parent_iri or None, source=source or None, original_name=original_name or None, annotations=annots)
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
        tree = query.get_hierarchy(root_label=root_label or None, depth=depth if depth >= 0 else None)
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

    # --- Merge & Diff tools ---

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
        """Batch import variables (JSON array)."""
        try:
            var_list = json.loads(variables)
        except ValueError as e:
            return ToolResponse(success=False, error=ToolError(code="VALIDATION_ERROR", message=f"Invalid JSON: {e}")).model_dump_json()
        result = merge_engine.import_batch(var_list)
        return ToolResponse(success=True, data=result).model_dump_json()

    @mcp.tool()
    def get_provenance(class_iri: str) -> str:
        """Get provenance information for a class."""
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

    # --- External Cross-Reference tools ---
    import yaml as yaml_lib
    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    config = {}
    if os.path.exists(config_path):
        with open(config_path) as f:
            config = yaml_lib.safe_load(f)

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
        """Import an external class into the local ontology."""
        ext = xref.get_external_class(iri, source)
        if ext is None:
            return ToolResponse(success=False, error=ToolError(code="EXTERNAL_API_ERROR", message="Could not fetch external class")).model_dump_json()
        try:
            annots = json.loads(annotations) if annotations else {}
        except ValueError as e:
            return ToolResponse(success=False, error=ToolError(code="VALIDATION_ERROR", message=f"Invalid JSON: {e}")).model_dump_json()
        local_iri = store.create_class(label=ext["label"], definition=ext.get("definition", ""),
                                        parent_iri=parent_iri or None, source=ext.get("source_ontology", source),
                                        original_name=ext["label"], annotations=annots)
        if local_iri is None:
            return ToolResponse(success=False, error=ToolError(code="DUPLICATE", message=f"Class '{ext['label']}' already exists")).model_dump_json()
        if link_type == "equivalent":
            store.add_equivalence(local_iri, iri)
        else:
            store.add_see_also(local_iri, iri)
        return ToolResponse(success=True, data={"iri": local_iri, "external_iri": iri, "link_type": link_type}).model_dump_json()

    @mcp.tool()
    def prefetch_xref(labels: str, ontologies: str = "") -> str:
        """Batch pre-fetch BioPortal results for all labels (comma-separated)."""
        label_list = [l.strip() for l in labels.split(",") if l.strip()]
        onto_list = [o.strip() for o in ontologies.split(",") if o.strip()] if ontologies else None
        count = xref.prefetch(label_list, onto_list)
        return ToolResponse(success=True, data={"cached_results": count, "labels_processed": len(label_list)}).model_dump_json()

    return mcp


if __name__ == "__main__":
    server = create_server()
    server.run()
