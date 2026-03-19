# ontology-builder-mcp/engine/merge.py
"""Stub MergeEngine — will be replaced by full implementation in Task 7."""
from __future__ import annotations
from typing import Any


class MergeEngine:
    """Handles class merging, diff, batch import for the ontology.

    This is a minimal stub so that server.py can import and register the
    merge/provenance tools.  Task 7 will replace method bodies with full
    implementations.
    """

    def __init__(self, onto, store):
        self.onto = onto
        self.store = store

    # ------------------------------------------------------------------
    # Merge helpers
    # ------------------------------------------------------------------

    def propose_merge(self, class_iri_a: str, class_iri_b: str):
        """Preview what merging two classes would look like.

        Returns a dict with merge preview info, or None if a class is missing.
        """
        cls_a = self.store.get_class(iri=class_iri_a)
        cls_b = self.store.get_class(iri=class_iri_b)
        if cls_a is None or cls_b is None:
            return None
        return {
            "class_a": cls_a,
            "class_b": cls_b,
            "proposed_label": cls_a.get("label"),
            "proposed_definition": cls_a.get("definition") or cls_b.get("definition"),
            "merged_annotations": {
                **cls_b.get("annotations", {}),
                **cls_a.get("annotations", {}),
            },
            "note": "stub — full merge logic pending Task 7",
        }

    def execute_merge(self, class_iri_a: str, class_iri_b: str, keep: str = "a"):
        """Merge two classes.  keep='a' or 'b' chooses the survivor.

        Returns the IRI of the surviving class, or None if a class is missing.
        """
        cls_a = self.store.get_class(iri=class_iri_a)
        cls_b = self.store.get_class(iri=class_iri_b)
        if cls_a is None or cls_b is None:
            return None
        survivor_iri = class_iri_a if keep == "a" else class_iri_b
        removed_iri = class_iri_b if keep == "a" else class_iri_a
        self.store.remove_class(removed_iri, cascade=False)
        return survivor_iri

    # ------------------------------------------------------------------
    # Diff
    # ------------------------------------------------------------------

    def diff_ontologies(self, path_a: str, path_b: str) -> dict:
        """Compare two OWL files and return added/removed/unchanged class IRIs.

        Stub implementation — returns empty diff with a note.
        """
        return {
            "added": [],
            "removed": [],
            "unchanged": [],
            "note": "stub — full diff logic pending Task 7",
        }

    # ------------------------------------------------------------------
    # Batch import
    # ------------------------------------------------------------------

    def import_batch(self, variables: list) -> dict:
        """Batch-import a list of variable dicts as OWL classes.

        Each variable should have at least 'label' and 'definition' keys.
        Returns counts of created/skipped/failed.
        """
        created = []
        skipped = []
        failed = []

        for var in variables:
            label = var.get("label", "")
            definition = var.get("definition", "")
            if not label:
                failed.append({"variable": var, "reason": "missing label"})
                continue
            iri = self.store.create_class(
                label=label,
                definition=definition,
                parent_iri=var.get("parent_iri"),
                source=var.get("source"),
                original_name=var.get("original_name"),
                annotations=var.get("annotations", {}),
            )
            if iri is None:
                skipped.append(label)
            else:
                created.append(iri)

        return {
            "created": created,
            "skipped": skipped,
            "failed": failed,
        }
