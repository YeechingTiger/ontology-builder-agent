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
        self._db_path = None
        self._ensure_annotation_properties()

    def _ensure_annotation_properties(self):
        """Create annotation properties for skos, dcterms, and spaceo namespaces."""
        with self.onto:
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

    def create_class(self, label, definition, parent_iri=None, source=None, original_name=None, annotations=None):
        """Create a new OWL class. Returns IRI or None if duplicate."""
        if self.onto[label]:
            return None
        with self.onto:
            if parent_iri:
                parent = self.onto[self._local_name(parent_iri)]
                if parent is None:
                    parent = Thing
            else:
                parent = Thing
            cls = type(label, (parent,), {"namespace": self.onto})
            cls.label = [label]
            cls.skos_definition = [definition]
            cls.dcterms_created = [datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")]
            if source:
                cls.dcterms_source = [source]
            if original_name:
                cls.spaceo_originalName = [original_name]
            if annotations:
                for key, value in annotations.items():
                    if key == "owl:equivalentClass":
                        continue
                    prop_name = key.replace(":", "_").replace("/", "_")
                    if hasattr(cls, prop_name):
                        setattr(cls, prop_name, [value])
        return cls.iri

    def add_equivalence(self, local_iri, external_iri):
        """Add owl:equivalentClass axiom."""
        cls = self.onto[self._local_name(local_iri)]
        if cls is None:
            return False
        # Look up or create external class OUTSIDE any onto context block.
        # Only look up locally if the external IRI belongs to this ontology's namespace;
        # otherwise skip straight to stub creation to prevent silent self-equivalence
        # when an external class happens to share a local name.
        if external_iri.startswith(self.onto.base_iri):
            ext_cls = self.onto[self._local_name(external_iri)]
        else:
            ext_cls = None
        if ext_cls is None:
            if "#" in external_iri:
                ext_ns = external_iri.rsplit("#", 1)[0] + "#"
            else:
                ext_ns = external_iri.rsplit("/", 1)[0] + "/"
            # Use the same World as self.onto to avoid cross-world reference issues
            world = self.onto.world
            ext_onto = world.get_ontology(ext_ns)
            with ext_onto:
                ext_cls = type(self._local_name(external_iri), (Thing,), {"namespace": ext_onto})
        with self.onto:
            cls.equivalent_to.append(ext_cls)
        return True

    def add_see_also(self, local_iri, related_iri):
        """Add rdfs:seeAlso link."""
        cls = self.onto[self._local_name(local_iri)]
        if cls is None:
            return False
        with self.onto:
            if not hasattr(cls, "seeAlso"):
                cls.seeAlso = []
            current = list(cls.seeAlso) if cls.seeAlso else []
            # NOTE: stores as string literal in v1; proper URI reference requires owlready2 IRI wrapper
            current.append(related_iri)
            cls.seeAlso = current
        return True

    def get_class(self, iri=None, label=None):
        """Retrieve class details by IRI or label, including OWL restrictions."""
        cls = None
        if iri:
            cls = self.onto[self._local_name(iri)]
        elif label:
            cls = self.onto[label]
        if cls is None:
            return None

        parents = [p for p in cls.is_a if p is not Thing and hasattr(p, "iri")]
        parent_iri = parents[0].iri if parents else None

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

        equiv = [eq.iri for eq in cls.equivalent_to if hasattr(eq, "iri")]
        if equiv:
            annots["owl:equivalentClass"] = equiv

        # Extract OWL restrictions (someValuesFrom, allValuesFrom, cardinality, etc.)
        restrictions = []
        for superclass in cls.is_a:
            if hasattr(superclass, "property") and hasattr(superclass, "type"):
                rest = {}
                prop = superclass.property
                rest["property"] = prop.label[0] if prop.label else prop.name
                rest["property_iri"] = prop.iri
                # Determine restriction type and filler
                rtype = superclass.type
                # owlready2 restriction type constants:
                # 24=some, 25=only, 26=exactly, 27=min, 28=max
                type_map = {24: "some", 25: "only", 26: "exactly", 27: "min", 28: "max"}
                rest["restriction_type"] = type_map.get(rtype, str(rtype))
                filler = superclass.value
                if hasattr(filler, "iri"):
                    rest["filler"] = filler.label[0] if hasattr(filler, "label") and filler.label else filler.name
                    rest["filler_iri"] = filler.iri
                else:
                    rest["filler"] = str(filler)
                if rtype in (26, 27, 28):
                    rest["cardinality"] = superclass.cardinality
                restrictions.append(rest)

        return {
            "iri": cls.iri,
            "label": cls.label[0] if cls.label else None,
            "definition": cls.skos_definition[0] if hasattr(cls, "skos_definition") and cls.skos_definition else None,
            "parent_iri": parent_iri,
            "annotations": annots,
            "restrictions": restrictions,
        }

    def update_class(self, iri, fields_to_update):
        """Update class fields."""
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

    def remove_class(self, iri, cascade=False):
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

    def create_property(self, label, domain_iri, range_type, property_type="data"):
        """Create a data or object property."""
        domain_cls = self.onto[self._local_name(domain_iri)]
        if domain_cls is None:
            return None
        with self.onto:
            if property_type == "data":
                prop = type(label, (DataProperty,), {
                    "namespace": self.onto,
                    "domain": [domain_cls],
                    "range": [str],
                })
            else:
                prop = type(label, (ObjectProperty,), {
                    "namespace": self.onto,
                    "domain": [domain_cls],
                })
        return prop.iri

    def add_annotation(self, class_iri, annotation_property, value):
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

    def save_checkpoint(self):
        """Save current state as a checkpoint."""
        raise NotImplementedError("Checkpoint restore not yet supported — requires world-aware implementation")

    def restore_checkpoint(self, checkpoint_path):
        """Restore ontology from a saved checkpoint."""
        raise NotImplementedError("Checkpoint restore not yet supported — requires world-aware implementation")

    @staticmethod
    def _local_name(iri):
        """Extract local name from IRI."""
        if "#" in iri:
            return iri.split("#")[-1]
        return iri.rsplit("/", 1)[-1]
