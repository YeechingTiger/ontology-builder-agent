# ontology-builder-mcp/engine/axiom.py
from __future__ import annotations
from owlready2 import Thing, AllDisjoint


class AxiomEngine:
    """Adds OWL restriction axioms, disjointness declarations, and imports."""

    def __init__(self, onto, store):
        self.onto = onto
        self.store = store

    def add_restriction(
        self,
        class_iri: str,
        property_label: str,
        restriction_type: str,
        filler_iri_or_value: str,
        cardinality: int | None = None,
    ) -> bool:
        """Add an OWL restriction to a class.

        restriction_type: "some", "all", "exact", "min", "max"
        For "some"/"all", filler_iri_or_value is the filler class IRI.
        For "exact"/"min"/"max", cardinality is required, filler_iri_or_value is the filler class IRI.

        Returns True on success, False if class/property/filler not found.
        """
        cls = self.onto[self.store._local_name(class_iri)]
        if cls is None:
            return False

        prop = self.onto[property_label]
        if prop is None:
            return False

        # Resolve filler class
        filler = self.onto[self.store._local_name(filler_iri_or_value)]
        if filler is None:
            return False

        with self.onto:
            if restriction_type == "some":
                cls.is_a.append(prop.some(filler))
            elif restriction_type == "all":
                cls.is_a.append(prop.only(filler))
            elif restriction_type == "exact":
                if cardinality is None:
                    return False
                cls.is_a.append(prop.exactly(cardinality, filler))
            elif restriction_type == "min":
                if cardinality is None:
                    return False
                cls.is_a.append(prop.min(cardinality, filler))
            elif restriction_type == "max":
                if cardinality is None:
                    return False
                cls.is_a.append(prop.max(cardinality, filler))
            else:
                return False

        return True

    def add_disjoint(self, class_iris: list[str]) -> bool:
        """Declare a set of classes as mutually disjoint using AllDisjoint.

        Returns True on success, False if any class IRI is not found.
        """
        classes = []
        for iri in class_iris:
            cls = self.onto[self.store._local_name(iri)]
            if cls is None:
                return False
            classes.append(cls)

        with self.onto:
            AllDisjoint(classes)

        return True

    def add_import(self, ontology_iri: str) -> bool:
        """Add an owl:imports declaration to the ontology header.

        Returns True on success.
        """
        world = self.onto.world
        imported = world.get_ontology(ontology_iri)
        self.onto.imported_ontologies.append(imported)
        return True
