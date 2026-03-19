# ontology-builder-mcp/engine/export.py
from __future__ import annotations
import json
from owlready2 import Thing
from rdflib import Graph, URIRef, Literal, Namespace, XSD, OWL, RDF


SPACEO = Namespace("http://spacescans.org/ontology/spaceo#")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
DCTERMS = Namespace("http://purl.org/dc/terms/")
DCAT = Namespace("http://www.w3.org/ns/dcat#")

IRI_MAP = {
    SPACEO.skos_definition: SKOS.definition,
    SPACEO.skos_altLabel: SKOS.altLabel,
    SPACEO.dcterms_source: DCTERMS.source,
    SPACEO.dcterms_created: DCTERMS.created,
}


def _remap_graph(g):
    """Remap local annotation property IRIs to standard vocabulary IRIs."""
    # Remap predicates
    for old_iri, new_iri in IRI_MAP.items():
        for s, p, o in list(g.triples((None, old_iri, None))):
            g.remove((s, p, o))
            # Fix datatypes
            if isinstance(o, Literal):
                if new_iri == DCTERMS.created and str(o).endswith("Z"):
                    o = Literal(str(o), datatype=XSD.dateTime)
            g.add((s, new_iri, o))
        # Remove old annotation property declarations and replace with standard IRI
        for s, p, o in list(g.triples((old_iri, None, None))):
            g.remove((s, p, o))
            g.add((new_iri, p, o))

    # Fix confidence values to xsd:decimal
    spaceo_confidence = SPACEO.spaceo_confidence
    for s, p, o in list(g.triples((None, spaceo_confidence, None))):
        if isinstance(o, Literal):
            try:
                g.remove((s, p, o))
                g.add((s, p, Literal(str(o), datatype=XSD.decimal)))
            except Exception:
                pass

    # Bind prefixes
    g.bind("skos", SKOS)
    g.bind("dcterms", DCTERMS)
    g.bind("spaceo", SPACEO)
    g.bind("dcat", DCAT)

    # Add ontology metadata
    onto_uri = URIRef("http://spacescans.org/ontology/spaceo")
    if (onto_uri, DCTERMS.title, None) not in g:
        g.add((onto_uri, DCTERMS.title, Literal("SpacEO Exposome Ontology")))
        g.add((onto_uri, DCTERMS.description, Literal("Unified ontology of exposome variables from heterogeneous data dictionaries")))
        g.add((onto_uri, OWL.versionInfo, Literal("0.1.0")))

    return g


class ExportEngine:
    """Handles OWL serialization and catalog generation."""

    def __init__(self, onto, store):
        self.onto = onto
        self.store = store

    def export_owl(self, format, output_path):
        """Serialize ontology to OWL file. Supports turtle, rdfxml, ntriples, jsonld."""
        import tempfile, os

        if format == "rdfxml":
            fd, tmp_path = tempfile.mkstemp(suffix=".rdf")
            os.close(fd)
            try:
                self.onto.save(file=tmp_path, format="rdfxml")
                g = Graph()
                g.parse(tmp_path, format="xml")
                _remap_graph(g)
                g.serialize(destination=output_path, format="xml")
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
            return output_path

        fd, tmp_path = tempfile.mkstemp(suffix=".rdf")
        os.close(fd)
        try:
            self.onto.save(file=tmp_path, format="rdfxml")
            g = Graph()
            g.parse(tmp_path, format="xml")
            _remap_graph(g)
            format_map = {"turtle": "turtle", "ntriples": "nt", "jsonld": "json-ld"}
            rdflib_format = format_map.get(format, "turtle")
            g.serialize(destination=output_path, format=rdflib_format)
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
        return output_path

    def export_catalog(self, format, output_path):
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
        else:
            self._write_markdown_catalog(entries, output_path)
        return output_path

    def _write_markdown_catalog(self, entries, output_path):
        lines = ["# Exposome Variable Catalog\n"]
        grouped = {}
        for entry in entries:
            top = entry["label"]
            current_entry = entry
            while current_entry and current_entry.get("parent_iri"):
                parent_entry = self.store.get_class(iri=current_entry["parent_iri"])
                if not parent_entry:
                    break
                top = parent_entry["label"]
                current_entry = parent_entry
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
