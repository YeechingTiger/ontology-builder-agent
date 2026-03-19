# ontology-builder-mcp/engine/sparql.py
from __future__ import annotations
import os
import tempfile
from rdflib import Graph, Literal, Namespace, XSD


# Standard namespace bindings
SPACEO = Namespace("http://spacescans.org/ontology/spaceo#")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
DCTERMS = Namespace("http://purl.org/dc/terms/")
OWL = Namespace("http://www.w3.org/2002/07/owl#")
RDFS = Namespace("http://www.w3.org/2000/01/rdf-schema#")
RDF = Namespace("http://www.w3.org/1999/02/22-rdf-syntax-ns#")


class SparqlEngine:
    """Execute SPARQL queries against an owlready2 ontology via rdflib."""

    def __init__(self, onto):
        self.onto = onto

    def _to_rdflib_graph(self) -> Graph:
        """Serialize the owlready2 ontology to a temp file and load into rdflib."""
        fd, tmp_path = tempfile.mkstemp(suffix=".rdf")
        os.close(fd)
        try:
            self.onto.save(file=tmp_path, format="rdfxml")
            g = Graph()
            g.parse(tmp_path, format="xml")
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

        # Normalize xsd:string typed literals to plain literals so that SPARQL
        # queries like ASK { ?cls rdfs:label "AirExposure" } match correctly.
        # rdflib 7.x does not treat xsd:string and plain literals as equal in
        # SPARQL pattern matching (despite SPARQL 1.1 saying they should be).
        triples_to_replace = [
            (s, p, o)
            for s, p, o in g
            if isinstance(o, Literal) and o.datatype == XSD.string and o.language is None
        ]
        for s, p, o in triples_to_replace:
            g.remove((s, p, o))
            g.add((s, p, Literal(str(o))))

        # Bind standard prefixes
        g.bind("spaceo", SPACEO)
        g.bind("skos", SKOS)
        g.bind("dcterms", DCTERMS)
        g.bind("owl", OWL)
        g.bind("rdfs", RDFS)
        g.bind("rdf", RDF)

        return g

    def query(self, sparql_string: str, format: str = "json") -> list[dict] | bool:
        """Execute a SPARQL query.

        For SELECT queries: returns a list of dicts (one per row, keys are variable names).
        For ASK queries: returns a bool.

        Args:
            sparql_string: The SPARQL query string. Standard prefixes (owl, rdfs, rdf,
                           skos, dcterms, spaceo) are pre-bound and can be used without
                           explicit PREFIX declarations.
            format: Output format hint (currently only "json" is supported).

        Returns:
            list[dict] for SELECT queries, bool for ASK queries.
        """
        g = self._to_rdflib_graph()

        # Inject prefix declarations if not already present, so users can use
        # short prefixes without explicit PREFIX lines
        prefix_block = ""
        prefix_map = {
            "spaceo": str(SPACEO),
            "skos": str(SKOS),
            "dcterms": str(DCTERMS),
            "owl": str(OWL),
            "rdfs": str(RDFS),
            "rdf": str(RDF),
        }
        for prefix, uri in prefix_map.items():
            # Only add if the query doesn't already declare this prefix
            if f"PREFIX {prefix}:" not in sparql_string.upper().replace("prefix", "PREFIX"):
                prefix_block += f"PREFIX {prefix}: <{uri}>\n"

        full_query = prefix_block + sparql_string

        result = g.query(full_query)

        # ASK query
        if result.type == "ASK":
            return bool(result.askAnswer)

        # SELECT query
        rows = []
        for row in result:
            binding = {}
            for var in result.vars:
                val = row[var]
                if val is not None:
                    binding[str(var)] = str(val)
            rows.append(binding)
        return rows
