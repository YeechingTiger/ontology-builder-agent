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

    def export_owl(self, format, output_path):
        """Serialize ontology to OWL file. Supports turtle, rdfxml, ntriples, jsonld."""
        if format == "rdfxml":
            self.onto.save(file=output_path, format="rdfxml")
            return output_path

        import tempfile, os
        fd, tmp_path = tempfile.mkstemp(suffix=".rdf")
        os.close(fd)
        try:
            self.onto.save(file=tmp_path, format="rdfxml")
            g = Graph()
            g.parse(tmp_path, format="xml")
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
