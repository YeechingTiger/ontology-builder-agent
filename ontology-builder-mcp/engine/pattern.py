# ontology-builder-mcp/engine/pattern.py
from __future__ import annotations
import os
import yaml
from owlready2 import Thing


class PatternEngine:
    """Load and apply OWL design pattern templates from YAML files."""

    def __init__(self, onto, store, axiom_engine):
        self.onto = onto
        self.store = store
        self.axiom_engine = axiom_engine
        self._patterns_dir = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), "patterns"
        )

    def list_patterns(self) -> list[str]:
        """Return list of available pattern names (filename stems)."""
        if not os.path.isdir(self._patterns_dir):
            return []
        return [
            f.replace(".yaml", "").replace(".yml", "")
            for f in sorted(os.listdir(self._patterns_dir))
            if f.endswith((".yaml", ".yml"))
        ]

    def get_pattern(self, name: str) -> dict | None:
        """Load and return a pattern definition by name. Returns None if not found."""
        for ext in (".yaml", ".yml"):
            path = os.path.join(self._patterns_dir, name + ext)
            if os.path.exists(path):
                with open(path) as f:
                    return yaml.safe_load(f)
        return None

    def apply_pattern(self, name: str, variables: dict) -> list[str] | None:
        """Instantiate a design pattern template.

        Args:
            name: Pattern name (e.g., "measurement").
            variables: Dict mapping template parameter names to values (labels or IRIs).

        Returns:
            List of created IRIs, or empty list/None on failure.
        """
        pattern = self.get_pattern(name)
        if pattern is None:
            return None

        # Validate required parameters
        params = pattern.get("params", {})
        for param_name, param_def in params.items():
            if param_def.get("required", False) and param_name not in variables:
                return []

        created_iris = []

        for item in pattern.get("creates", []):
            if "class" not in item:
                continue

            # Substitute variables in class label
            class_label = self._substitute(item["class"], variables)
            parent_ref = self._substitute(item.get("parent", ""), variables)
            definition = self._substitute(item.get("definition", f"Instance of pattern {name}"), variables)

            # Create the class
            iri = self.store.create_class(
                label=class_label,
                definition=definition,
                parent_iri=parent_ref or None,
            )
            if iri is None:
                continue

            created_iris.append(iri)

            # Apply restrictions
            for restriction in item.get("restrictions", []):
                prop_label = restriction["property"]
                rtype = restriction["type"]
                filler_ref = self._substitute(restriction["filler"], variables)

                self.axiom_engine.add_restriction(
                    class_iri=iri,
                    property_label=prop_label,
                    restriction_type=rtype,
                    filler_iri_or_value=filler_ref,
                )

        return created_iris

    def create_value_partition(
        self,
        class_label: str,
        values: list[str],
        parent_iri: str | None = None,
    ) -> dict:
        """Create a closed set of named individuals (value partition).

        Creates:
        - A parent class for the partition
        - One NamedIndividual per value
        - owl:oneOf closure on the class

        Args:
            class_label: Label for the partition class.
            values: List of value labels (each becomes a NamedIndividual).
            parent_iri: Optional parent class IRI.

        Returns:
            {"class_iri": str, "individual_iris": list[str]}
        """
        # Create the partition class
        class_iri = self.store.create_class(
            label=class_label,
            definition=f"Value partition: {', '.join(values)}",
            parent_iri=parent_iri,
        )

        individual_iris = []
        with self.onto:
            partition_cls = self.onto[class_label]

            # Create individuals
            individuals = []
            for val_label in values:
                ind = partition_cls(val_label)
                ind.label = [val_label]
                individuals.append(ind)
                individual_iris.append(ind.iri)

            # Add owl:oneOf closure — make the class equivalent to the enumeration
            from owlready2 import OneOf
            partition_cls.equivalent_to.append(OneOf(individuals))

        return {
            "class_iri": class_iri,
            "individual_iris": individual_iris,
        }

    @staticmethod
    def _substitute(template: str, variables: dict) -> str:
        """Replace {var} placeholders with values from variables dict."""
        result = template
        for key, value in variables.items():
            result = result.replace(f"{{{key}}}", str(value))
        return result
