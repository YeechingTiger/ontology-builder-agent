# ontology-builder-mcp/engine/reasoner.py
from __future__ import annotations
import shutil
from owlready2 import Thing, Nothing


class ReasonerEngine:
    """Wraps owlready2's HermiT DL reasoner."""

    def __init__(self, onto):
        self.onto = onto

    def run(self, infer_property_values: bool = True) -> dict:
        """Run the HermiT reasoner on the ontology.

        Returns:
            {
                "consistent": bool | None,
                "unsatisfiable_classes": list[str],
                "inferred_subsumptions": list[dict],
                "error": str (only if Java is missing)
            }
        """
        if shutil.which("java") is None:
            return {
                "consistent": None,
                "unsatisfiable_classes": [],
                "inferred_subsumptions": [],
                "error": "Java not installed — HermiT reasoner requires a Java runtime",
            }

        # Snapshot pre-reasoning parent lists so we can detect new inferred subsumptions
        pre_parents = {}
        for cls in self.onto.classes():
            pre_parents[cls.iri] = set(
                p.iri for p in cls.is_a if hasattr(p, "iri") and p is not Thing
            )

        try:
            from owlready2 import sync_reasoner_hermit
            with self.onto:
                sync_reasoner_hermit(
                    self.onto.world,
                    infer_property_values=infer_property_values,
                )
        except Exception as e:
            error_msg = str(e)
            # Handle Java not actually runnable (e.g. macOS stub)
            try:
                from owlready2.base import OwlReadyJavaError
                if isinstance(e, OwlReadyJavaError):
                    return {
                        "consistent": None,
                        "unsatisfiable_classes": [],
                        "inferred_subsumptions": [],
                        "error": f"Java not runnable — HermiT reasoner requires a working Java runtime: {error_msg}",
                    }
            except ImportError:
                pass
            if "Inconsistent" in error_msg or "inconsistent" in error_msg:
                # Collect unsatisfiable classes (those now equivalent to Nothing)
                unsatisfiable = []
                for cls in self.onto.classes():
                    if Nothing in cls.equivalent_to or cls is Nothing:
                        unsatisfiable.append(cls.iri)
                return {
                    "consistent": False,
                    "unsatisfiable_classes": unsatisfiable,
                    "inferred_subsumptions": [],
                }
            # Re-raise unexpected errors
            return {
                "consistent": None,
                "unsatisfiable_classes": [],
                "inferred_subsumptions": [],
                "error": f"Reasoner error: {error_msg}",
            }

        # Detect unsatisfiable classes
        unsatisfiable = []
        for cls in self.onto.classes():
            if Nothing in cls.equivalent_to:
                unsatisfiable.append(cls.iri)

        # Detect newly inferred subsumptions
        inferred = []
        for cls in self.onto.classes():
            current_parents = set(
                p.iri for p in cls.is_a if hasattr(p, "iri") and p is not Thing
            )
            old_parents = pre_parents.get(cls.iri, set())
            new_parents = current_parents - old_parents
            for parent_iri in new_parents:
                inferred.append({
                    "child": cls.iri,
                    "parent": parent_iri,
                })

        consistent = len(unsatisfiable) == 0
        return {
            "consistent": consistent,
            "unsatisfiable_classes": unsatisfiable,
            "inferred_subsumptions": inferred,
        }
