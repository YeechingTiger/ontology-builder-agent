# ontology-builder-mcp/engine/merge.py
from __future__ import annotations
import owlready2


class MergeEngine:
    """Merge, diff, and batch import operations on the ontology."""

    def __init__(self, onto, store):
        self.onto = onto
        self.store = store

    def propose_merge(self, class_iri_a, class_iri_b):
        cls_a = self.store.get_class(iri=class_iri_a)
        cls_b = self.store.get_class(iri=class_iri_b)
        if not cls_a or not cls_b:
            return None
        return {
            "merged_label": cls_a["label"],
            "merged_definition": cls_a["definition"],
            "alternative_label": cls_b["label"],
            "alternative_definition": cls_b["definition"],
            "combined_annotations": {**cls_a.get("annotations", {}), **cls_b.get("annotations", {})},
            "class_a_iri": class_iri_a,
            "class_b_iri": class_iri_b,
        }

    def execute_merge(self, class_iri_a, class_iri_b, keep="a"):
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
            for child in list(victim_cls.subclasses()):
                child.is_a = [survivor_cls if p == victim_cls else p for p in child.is_a]
            victim_label = victim_cls.label[0] if victim_cls.label else victim_name
            self.store.add_annotation(survivor_iri, "skos:altLabel", victim_label)
            owlready2.destroy_entity(victim_cls)
        return survivor_iri

    def diff_ontologies(self, path_a, path_b):
        world_a = owlready2.World()
        world_b = owlready2.World()
        try:
            onto_a = world_a.get_ontology(f"file://{path_a}").load()
            onto_b = world_b.get_ontology(f"file://{path_b}").load()
            classes_a = {cls.name for cls in onto_a.classes()}
            classes_b = {cls.name for cls in onto_b.classes()}
        finally:
            world_a.close()
            world_b.close()
        return {
            "added": list(classes_b - classes_a),
            "removed": list(classes_a - classes_b),
            "unchanged": list(classes_a & classes_b),
        }

    def import_batch(self, variables):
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
            iri = self.store.create_class(label=label, definition=var.get("definition", ""),
                                          parent_iri=parent_iri, source=var.get("source"),
                                          original_name=var.get("original_name", label))
            if iri:
                created.append({"label": label, "iri": iri})
        return {"created": created, "skipped_duplicates": skipped_duplicates, "conflicts": conflicts}
