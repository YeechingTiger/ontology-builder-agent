# ontology-builder-mcp/server.py
#
# 16 core tools mapped to the 6 cognitive operations of ontology engineering:
#   READ (3):      get_hierarchy, get_class, search_classes
#   EXTERNAL (1):  lookup_bioportal
#   BUILD (7):     create_class, create_property, add_annotation,
#                  add_restriction, add_disjoint, update_class, remove_class
#   VALIDATE (3):  validate_ontology, sparql_query, run_reasoner
#   EXPORT (2):    export_owl, export_catalog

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
    """Create and configure the MCP server with 16 core ontology engineering tools."""
    mcp = FastMCP("ontology-builder")

    # Load config first — namespace and BioPortal settings
    import yaml as yaml_lib
    config_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    config = {}
    if os.path.exists(config_path):
        with open(config_path) as f:
            config = yaml_lib.safe_load(f)

    if onto is None:
        db_path = os.path.join(os.path.dirname(__file__), "data", "ontology.sqlite3")
        if os.path.exists(db_path):
            default_world.set_backend(filename=db_path)
        namespace = config.get("namespace", "http://example.org/ontology#")
        onto = get_ontology(namespace)
        if not os.path.exists(db_path):
            with onto:
                pass

    store = OntologyStore(onto)
    query = QueryEngine(onto, store)
    export = ExportEngine(onto, store)
    axiom = AxiomEngine(onto, store)
    reasoner = ReasonerEngine(onto)
    sparql_engine = SparqlEngine(onto)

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
        """Return the class hierarchy as a nested tree of {label, iri, children}. Use this to understand the overall ontology structure or a subtree. Pass root_label to scope to a subtree. Pass depth to limit tree depth (0 = root only, 1 = root + direct children, etc.). Returns [] if root_label is not found."""
        tree = query.get_hierarchy(root_label=root_label or None, depth=depth if depth >= 0 else None)
        return ToolResponse(success=True, data=tree).model_dump_json()

    @mcp.tool()
    def get_class(iri: str = "", label: str = "") -> str:
        """Return full details for a single OWL class: label, definition, parent_iri, annotations (source, confidence, altLabels, equivalentClass), and OWL restrictions (someValuesFrom, allValuesFrom, cardinality constraints with property and filler). Use this when you need to inspect a class before modifying it or to verify restrictions were applied correctly. Lookup by iri or label."""
        result = store.get_class(iri=iri or None, label=label or None)
        if result is None:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class not found")).model_dump_json()
        return ToolResponse(success=True, data=result).model_dump_json()

    @mcp.tool()
    def search_classes(query_text: str, match_type: str = "fuzzy", limit: int = 10) -> str:
        """Search the ontology for classes matching a text query. Returns a list of {label, iri, definition, score} sorted by relevance. Use this to find existing classes before creating new ones (avoid duplicates). match_type: "exact" matches label exactly, "fuzzy" scores by token overlap across label and definition. Each result includes the definition so you can evaluate relevance without calling get_class on each."""
        results = query.search_classes(query_text, match_type, limit)
        return ToolResponse(success=True, data=results).model_dump_json()

    # =====================================================================
    # EXTERNAL — Check what exists in other ontologies (1 tool)
    # =====================================================================

    @mcp.tool()
    def lookup_bioportal(query_text: str, ontologies: str = "", limit: int = 10) -> str:
        """Search BioPortal for existing ontology classes that match a term. Returns a list of {iri, label, definition, source_ontology}. Use this to find standard ontology terms (e.g., from ENVO, CHEBI, EFO) before creating a new class, so you can reuse or cross-reference established concepts. Pass ontologies as comma-separated acronyms (e.g., "ENVO,CHEBI") to restrict search scope. Results are cached for 7 days."""
        onto_list = [o.strip() for o in ontologies.split(",") if o.strip()] if ontologies else None
        results = xref.lookup_bioportal(query_text, onto_list, limit)
        return ToolResponse(success=True, data=results).model_dump_json()

    # =====================================================================
    # BUILD — Create and modify OWL structure (7 tools)
    # =====================================================================

    @mcp.tool()
    def create_class(label: str, definition: str, parent_iri: str = "", source: str = "", original_name: str = "", annotations: str = "{}") -> str:
        """Create a new OWL class in the ontology. Returns {iri} on success. The label becomes both the local name and rdfs:label. parent_iri sets rdfs:subClassOf (defaults to owl:Thing). source sets dcterms:source. original_name records the raw variable name from a data dictionary. annotations is a JSON object of extra annotation properties (e.g., {"spaceo_confidence": "0.95"}). Fails with DUPLICATE if a class with this label already exists — use search_classes first to check."""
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
        """Create an OWL data or object property. Returns {iri} on success. property_type: "data" for literal-valued properties (range defaults to xsd:string), "object" for class-valued properties. domain_iri must be an existing class IRI. The property label is used as the local name and is referenced by add_restriction. Fails with NOT_FOUND if the domain class doesn't exist."""
        iri = store.create_property(label, domain_iri, range_type, property_type)
        if iri is None:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Domain class not found")).model_dump_json()
        return ToolResponse(success=True, data={"iri": iri}).model_dump_json()

    @mcp.tool()
    def add_annotation(class_iri: str, annotation_property: str, value: str) -> str:
        """Add or update an annotation property value on an existing class. annotation_property uses prefixed form: "skos:definition", "skos:altLabel", "dcterms:source", or custom properties like "spaceo_confidence". For skos:altLabel, values are appended (multi-valued); for other properties, the value is replaced. Returns {class_iri} on success."""
        ok = store.add_annotation(class_iri, annotation_property, value)
        if not ok:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class not found")).model_dump_json()
        return ToolResponse(success=True, data={"class_iri": class_iri}).model_dump_json()

    @mcp.tool()
    def add_restriction(class_iri: str, property_label: str, restriction_type: str, filler_iri: str, cardinality: int = -1) -> str:
        """Add an OWL restriction axiom to a class (class_iri rdfs:subClassOf <restriction>). restriction_type: "some" (existential — someValuesFrom), "all" (universal — allValuesFrom), "exact"/"min"/"max" (cardinality — requires the cardinality parameter). property_label is the local name of an existing property. filler_iri is the IRI of the filler class. Use this to express constraints like "PM25 measuresQuality some AirQuality". Verify with get_class to see restrictions on a class."""
        card = cardinality if cardinality >= 0 else None
        ok = axiom.add_restriction(class_iri=class_iri, property_label=property_label, restriction_type=restriction_type, filler_iri_or_value=filler_iri, cardinality=card)
        if not ok:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class, property, or filler not found")).model_dump_json()
        return ToolResponse(success=True, data={"class_iri": class_iri, "restriction_type": restriction_type}).model_dump_json()

    @mcp.tool()
    def add_disjoint(class_iris: str) -> str:
        """Declare a set of classes as mutually disjoint (owl:AllDisjoint). class_iris is a JSON array of IRI strings, e.g., '["http://...#PM25", "http://...#NO2"]'. Use this for sibling classes that cannot overlap (an individual cannot be both PM25 and NO2). Fails with NOT_FOUND if any IRI is missing."""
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
        """Modify an existing class. fields_to_update is a JSON object with optional keys: "label" (rename), "definition" (new skos:definition), "parent_iri" (reparent under a different class). Only specified fields are changed. Use this to fix definitions, rename classes, or restructure the hierarchy by moving a class to a new parent."""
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
        """Delete an OWL class from the ontology. Returns {removed: [list of removed IRIs]}. Set cascade=true to also delete all subclasses recursively. Without cascade, only the specified class is removed (its subclasses become children of owl:Thing). Use get_hierarchy first to check what would be affected."""
        removed = store.remove_class(iri, cascade)
        if not removed:
            return ToolResponse(success=False, error=ToolError(code="NOT_FOUND", message="Class not found")).model_dump_json()
        return ToolResponse(success=True, data={"removed": removed}).model_dump_json()

    # =====================================================================
    # VALIDATE — Check correctness (3 tools)
    # =====================================================================

    @mcp.tool()
    def validate_ontology() -> str:
        """Run structural validation on the ontology. Returns {errors: [...], warnings: [...]}. Checks for: classes without rdfs:label, classes without skos:definition, orphan classes (no parent and no children). Use this after building or modifying the ontology to catch structural issues before export."""
        report = query.validate_ontology()
        return ToolResponse(success=True, data=report).model_dump_json()

    @mcp.tool()
    def sparql_query(query_str: str, format: str = "json") -> str:
        """Execute a SPARQL query against the ontology. For SELECT: returns a list of {var: value} binding dicts. For ASK: returns a boolean. Pre-bound prefixes (no PREFIX declaration needed): spaceo, skos, dcterms, owl, rdfs, rdf. Use this to answer competency questions, find restriction patterns, count classes, or query any RDF triple pattern that the other tools don't cover directly."""
        try:
            result = sparql_engine.query(query_str, format)
            return ToolResponse(success=True, data=result).model_dump_json()
        except Exception as e:
            return ToolResponse(success=False, error=ToolError(code="VALIDATION_ERROR", message=str(e))).model_dump_json()

    @mcp.tool()
    def run_reasoner(infer_property_values: bool = True) -> str:
        """Run the HermiT DL reasoner on the ontology. Returns {consistent: bool, unsatisfiable_classes: [...], inferred_subsumptions: [...]}. Checks logical consistency and discovers implied subclass relationships. Requires a Java runtime — returns an error message if Java is not available. Use this after adding restrictions or disjointness axioms to verify the ontology is logically coherent."""
        result = reasoner.run(infer_property_values=infer_property_values)
        if "error" in result:
            return ToolResponse(success=False, error=ToolError(code="VALIDATION_ERROR", message=result["error"])).model_dump_json()
        return ToolResponse(success=True, data=result).model_dump_json()

    # =====================================================================
    # EXPORT — Ship the result (2 tools)
    # =====================================================================

    @mcp.tool()
    def export_owl(format: str = "turtle", output_path: str = "") -> str:
        """Serialize the ontology to an OWL file on disk. Returns {path} of the written file. Formats: "turtle" (.ttl, default), "rdfxml" (.rdf), "ntriples" (.nt), "jsonld" (.json-ld). The export remaps internal annotation properties to standard vocabulary IRIs (skos:definition, dcterms:source, etc.) and adds ontology metadata. Use this to produce the final deliverable."""
        if not output_path:
            output_path = os.path.join(os.path.dirname(__file__), "data", f"ontology.{'ttl' if format == 'turtle' else format}")
        path = export.export_owl(format, output_path)
        return ToolResponse(success=True, data={"path": path}).model_dump_json()

    @mcp.tool()
    def export_catalog(format: str = "markdown", output_path: str = "") -> str:
        """Generate a human-readable catalog of all classes in the ontology. Returns {path} of the written file. Formats: "markdown" (grouped by top-level parent), "json" (array of class dicts), "yaml". Each entry includes label, definition, source, parent, and annotations. Use this to produce documentation or a review artifact."""
        if not output_path:
            ext = {"markdown": "md", "json": "json", "yaml": "yaml"}[format]
            output_path = os.path.join(os.path.dirname(__file__), "data", f"catalog.{ext}")
        path = export.export_catalog(format, output_path)
        return ToolResponse(success=True, data={"path": path}).model_dump_json()

    return mcp


mcp_server = create_server()

if __name__ == "__main__":
    mcp_server.run()
