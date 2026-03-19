# ontology-builder-mcp/engine/query.py
from __future__ import annotations
import re
from owlready2 import Thing


class QueryEngine:
    """Search, hierarchy traversal, similarity, and validation for the ontology."""

    def __init__(self, onto, store):
        self.onto = onto
        self.store = store

    def search_classes(self, query, match_type="fuzzy", limit=10):
        """Search classes by label/definition. match_type: exact, fuzzy, semantic."""
        if match_type == "semantic":
            match_type = "fuzzy"

        results = []
        query_lower = query.lower()
        query_tokens = self._tokenize(query_lower)

        for cls in self.onto.classes():
            label = cls.label[0] if cls.label else cls.name
            definition = cls.skos_definition[0] if hasattr(cls, "skos_definition") and cls.skos_definition else ""

            if match_type == "exact":
                if label.lower() == query_lower:
                    results.append({"label": label, "iri": cls.iri, "score": 1.0})
            else:
                label_tokens = self._tokenize(label.lower())
                def_tokens = self._tokenize(definition.lower())
                label_score = self._jaccard(query_tokens, label_tokens)
                def_score = self._jaccard(query_tokens, def_tokens)
                combined = 0.7 * label_score + 0.3 * def_score
                if combined > 0.1:
                    results.append({"label": label, "iri": cls.iri, "score": combined})

        results.sort(key=lambda r: r["score"], reverse=True)
        return results[:limit]

    def get_hierarchy(self, root_label=None, depth=None):
        if root_label:
            root = self.onto[root_label]
            if root is None:
                return []
            return [self._build_tree(root, depth, 0)]
        else:
            top = [cls for cls in self.onto.classes()
                   if Thing in cls.is_a or
                   not any(hasattr(p, "iri") and p is not Thing and p in self.onto.classes() for p in cls.is_a)]
            return [self._build_tree(cls, depth, 0) for cls in top]

    def get_children(self, iri=None, label=None):
        cls = self.onto[label] if label else self.onto[self.store._local_name(iri)]
        if cls is None:
            return []
        return [
            {"label": sub.label[0] if sub.label else sub.name, "iri": sub.iri}
            for sub in cls.subclasses()
        ]

    def get_ancestors(self, iri=None, label=None):
        cls = self.onto[label] if label else self.onto[self.store._local_name(iri)]
        if cls is None:
            return []
        ancestors = []
        current = cls
        while True:
            parents = [p for p in current.is_a if p is not Thing and hasattr(p, "iri")]
            if not parents:
                break
            parent = parents[0]
            ancestors.append({"label": parent.label[0] if parent.label else parent.name, "iri": parent.iri})
            current = parent
        return ancestors

    def find_similar(self, label, definition="", threshold=0.7):
        query_tokens = self._tokenize(label.lower()) | self._tokenize(definition.lower())
        results = []
        for cls in self.onto.classes():
            cls_label = cls.label[0] if cls.label else cls.name
            cls_def = cls.skos_definition[0] if hasattr(cls, "skos_definition") and cls.skos_definition else ""
            cls_tokens = self._tokenize(cls_label.lower()) | self._tokenize(cls_def.lower())
            score = self._jaccard(query_tokens, cls_tokens)
            if score >= threshold:
                results.append({"label": cls_label, "iri": cls.iri, "score": round(score, 3)})
        results.sort(key=lambda r: r["score"], reverse=True)
        return results

    def list_properties(self, iri=None, label=None):
        cls = self.onto[label] if label else self.onto[self.store._local_name(iri)]
        if cls is None:
            return []
        props = []
        for prop in self.onto.properties():
            if hasattr(prop, "domain") and cls in prop.domain:
                props.append({
                    "label": prop.label[0] if prop.label else prop.name,
                    "iri": prop.iri,
                    "type": "data" if hasattr(prop, "range") and prop.range and isinstance(prop.range[0], type) else "object",
                })
        return props

    def validate_ontology(self):
        errors = []
        warnings = []
        for cls in self.onto.classes():
            if not cls.label and cls.name != "Thing":
                warnings.append(f"Class {cls.iri} has no rdfs:label")
        for cls in self.onto.classes():
            if not (hasattr(cls, "skos_definition") and cls.skos_definition):
                warnings.append(f"Class {cls.iri} has no definition")
        for cls in self.onto.classes():
            parents = [p for p in cls.is_a if p is not Thing and hasattr(p, "iri")]
            children = list(cls.subclasses())
            if not parents and not children:
                warnings.append(f"Orphan class: {cls.iri}")
        return {"errors": errors, "warnings": warnings}

    def get_stats(self):
        classes = list(self.onto.classes())
        class_count = len(classes)
        max_depth = 0
        for cls in classes:
            depth = 0
            current = cls
            while True:
                parents = [p for p in current.is_a if p is not Thing and hasattr(p, "iri")]
                if not parents:
                    break
                current = parents[0]
                depth += 1
            max_depth = max(max_depth, depth)
        sources = set()
        for cls in classes:
            if hasattr(cls, "dcterms_source") and cls.dcterms_source:
                sources.update(cls.dcterms_source)
        return {
            "class_count": class_count,
            "max_depth": max_depth,
            "sources": list(sources),
            "property_count": len(list(self.onto.properties())),
        }

    def _build_tree(self, cls, max_depth, current_depth):
        node = {"label": cls.label[0] if cls.label else cls.name, "iri": cls.iri}
        if max_depth is not None and current_depth >= max_depth:
            return node
        children = list(cls.subclasses())
        if children:
            node["children"] = [self._build_tree(c, max_depth, current_depth + 1) for c in children]
        return node

    @staticmethod
    def _tokenize(text):
        text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
        tokens = re.split(r"[^a-zA-Z0-9]+", text)
        return {t.lower() for t in tokens if t}

    @staticmethod
    def _jaccard(set_a, set_b):
        if not set_a or not set_b:
            return 0.0
        intersection = set_a & set_b
        union = set_a | set_b
        return len(intersection) / len(union)
