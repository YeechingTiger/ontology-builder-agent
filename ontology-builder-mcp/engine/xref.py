from __future__ import annotations
import hashlib
import json
import os
import sqlite3
import time
from datetime import datetime, timezone
import httpx


class XrefEngine:
    """Cross-reference engine for BioPortal and OLS4 ontology lookups with caching."""

    def __init__(self, bioportal_api_key="", bioportal_base_url="https://data.bioontology.org",
                 ols_base_url="https://www.ebi.ac.uk/ols4/api", cache_ttl_days=7, cache_db_path=None):
        self.bioportal_api_key = bioportal_api_key or os.environ.get("BIOPORTAL_API_KEY", "")
        self.bioportal_base_url = bioportal_base_url
        self.ols_base_url = ols_base_url
        self.cache_ttl_seconds = cache_ttl_days * 86400
        if cache_db_path is None:
            cache_db_path = os.path.join(os.path.dirname(__file__), "..", "data", "xref_cache.sqlite3")
        self._db = sqlite3.connect(cache_db_path, check_same_thread=False)
        self._init_cache_table()

    def _init_cache_table(self):
        self._db.execute("""
            CREATE TABLE IF NOT EXISTS xref_cache (
                key TEXT PRIMARY KEY,
                data TEXT NOT NULL,
                created_at REAL NOT NULL
            )
        """)
        self._db.commit()

    def _cache_key(self, source, query, ontologies):
        raw = f"{source}:{query}:{ontologies}"
        return hashlib.md5(raw.encode()).hexdigest()

    def _cache_get(self, key):
        row = self._db.execute("SELECT data, created_at FROM xref_cache WHERE key = ?", (key,)).fetchone()
        if row is None:
            return None
        data, created_at = row
        if time.time() - created_at > self.cache_ttl_seconds:
            self._db.execute("DELETE FROM xref_cache WHERE key = ?", (key,))
            self._db.commit()
            return None
        return json.loads(data)

    def _cache_put(self, key, data):
        self._db.execute("INSERT OR REPLACE INTO xref_cache (key, data, created_at) VALUES (?, ?, ?)",
                         (key, json.dumps(data), time.time()))
        self._db.commit()

    def lookup_bioportal(self, query, ontologies=None, limit=10):
        onto_str = ",".join(ontologies) if ontologies else ""
        cache_key = self._cache_key("bioportal", query, onto_str)
        cached = self._cache_get(cache_key)
        if cached is not None:
            return cached[:limit]
        results = self._fetch_bioportal(query, ontologies, limit)
        self._cache_put(cache_key, results)
        return results[:limit]

    def _fetch_bioportal(self, query, ontologies=None, limit=10):
        params = {"q": query, "pagesize": limit}
        if ontologies:
            params["ontologies"] = ",".join(ontologies)
        headers = {}
        if self.bioportal_api_key:
            headers["Authorization"] = f"apikey token={self.bioportal_api_key}"
        for attempt in range(3):
            try:
                resp = httpx.get(f"{self.bioportal_base_url}/search", params=params, headers=headers, timeout=30.0)
                if resp.status_code == 200:
                    return self._parse_bioportal_results(resp.json())
                if resp.status_code == 429 or resp.status_code >= 500:
                    time.sleep(2 ** attempt)
                    continue
                return []
            except httpx.RequestError:
                time.sleep(2 ** attempt)
        return []

    def lookup_ols(self, query, ontologies=None, limit=10):
        onto_str = ",".join(ontologies) if ontologies else ""
        cache_key = self._cache_key("ols", query, onto_str)
        cached = self._cache_get(cache_key)
        if cached is not None:
            return cached[:limit]
        results = self._fetch_ols(query, ontologies, limit)
        self._cache_put(cache_key, results)
        return results[:limit]

    def _fetch_ols(self, query, ontologies=None, limit=10):
        params = {"q": query, "rows": limit}
        if ontologies:
            params["ontology"] = ",".join(o.lower() for o in ontologies)
        for attempt in range(3):
            try:
                resp = httpx.get(f"{self.ols_base_url}/search", params=params, timeout=30.0)
                if resp.status_code == 200:
                    return self._parse_ols_results(resp.json())
                if resp.status_code == 429:
                    time.sleep(2 ** attempt)
                    continue
                return []
            except httpx.RequestError:
                time.sleep(2 ** attempt)
        return []

    def get_external_class(self, iri, source="bioportal"):
        cache_key = self._cache_key(f"{source}_detail", iri, "")
        cached = self._cache_get(cache_key)
        if cached is not None:
            return cached[0] if cached else None
        if source == "bioportal":
            result = self._fetch_bioportal_class(iri)
        else:
            result = self._fetch_ols_class(iri)
        if result:
            self._cache_put(cache_key, [result])
        return result

    def _fetch_bioportal_class(self, iri):
        headers = {}
        if self.bioportal_api_key:
            headers["Authorization"] = f"apikey token={self.bioportal_api_key}"
        try:
            resp = httpx.get(f"{self.bioportal_base_url}/search",
                             params={"q": iri, "require_exact_match": "true"},
                             headers=headers, timeout=30.0)
            if resp.status_code == 200:
                results = self._parse_bioportal_results(resp.json())
                return results[0] if results else None
        except httpx.RequestError:
            pass
        return None

    def _fetch_ols_class(self, iri):
        try:
            import urllib.parse
            encoded = urllib.parse.quote_plus(urllib.parse.quote_plus(iri))
            resp = httpx.get(f"{self.ols_base_url}/terms/{encoded}", timeout=30.0)
            if resp.status_code == 200:
                data = resp.json()
                return {
                    "iri": data.get("iri", iri),
                    "label": data.get("label", ""),
                    "definition": data.get("description", [""])[0] if data.get("description") else "",
                    "source_ontology": data.get("ontology_name", ""),
                }
        except httpx.RequestError:
            pass
        return None

    def prefetch(self, labels, ontologies=None):
        cached_count = 0
        for label in labels:
            results = self._fetch_bioportal(label, ontologies)
            onto_str = ",".join(ontologies) if ontologies else ""
            cache_key = self._cache_key("bioportal", label, onto_str)
            self._cache_put(cache_key, results)
            cached_count += len(results)
            time.sleep(0.07)
        return cached_count

    def evaluate_match(
        self,
        query_label: str,
        query_definition: str,
        candidate: dict,
    ) -> dict:
        """Evaluate how well a BioPortal/OLS result matches a query concept.

        Returns a scored evaluation:
          - label_score: Jaccard similarity on label tokens (0-1)
          - definition_score: Jaccard similarity on definition tokens (0-1)
          - combined_score: weighted combination (0-1)
          - match_type: "exact", "strong", "moderate", "weak", "no_match"
          - reason: human-readable explanation of the score

        A match is only trustworthy if:
          1. The label is similar (not just a substring of a broader concept)
          2. The definition describes the same kind of thing
          3. The combined score exceeds a threshold
        """
        import re

        def tokenize(text):
            text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
            tokens = re.split(r"[^a-zA-Z0-9]+", text.lower())
            return {t for t in tokens if t and len(t) > 1}

        def jaccard(a, b):
            if not a or not b:
                return 0.0
            return len(a & b) / len(a | b)

        query_label_tokens = tokenize(query_label)
        query_def_tokens = tokenize(query_definition)

        cand_label = candidate.get("label", "")
        cand_def = candidate.get("definition", "")
        cand_label_tokens = tokenize(cand_label)
        cand_def_tokens = tokenize(cand_def)

        label_score = jaccard(query_label_tokens, cand_label_tokens)
        def_score = jaccard(query_def_tokens, cand_def_tokens)
        combined = 0.6 * label_score + 0.4 * def_score

        # Check for over-generalization: if the candidate label is much shorter
        # than the query, it's likely a broader concept (e.g., "pressure" for "vapor pressure deficit")
        specificity_ratio = len(cand_label_tokens) / max(len(query_label_tokens), 1)
        if specificity_ratio < 0.5 and label_score < 0.8:
            combined *= 0.5  # Penalize overly broad matches
            reason = f"Candidate '{cand_label}' is more general than query '{query_label}'"
        elif label_score > 0.8 and def_score > 0.3:
            reason = f"Strong label match ({label_score:.2f}) with compatible definition"
        elif label_score > 0.5:
            reason = f"Partial label match ({label_score:.2f}), definition similarity {def_score:.2f}"
        elif def_score > 0.5:
            reason = f"Weak label match but definition overlap ({def_score:.2f})"
        else:
            reason = f"Low similarity: label={label_score:.2f}, definition={def_score:.2f}"

        # Classify match type
        if combined >= 0.7:
            match_type = "exact"
        elif combined >= 0.5:
            match_type = "strong"
        elif combined >= 0.3:
            match_type = "moderate"
        elif combined >= 0.15:
            match_type = "weak"
        else:
            match_type = "no_match"

        return {
            "label_score": round(label_score, 3),
            "definition_score": round(def_score, 3),
            "combined_score": round(combined, 3),
            "specificity_ratio": round(specificity_ratio, 2),
            "match_type": match_type,
            "reason": reason,
            "candidate_label": cand_label,
            "candidate_iri": candidate.get("iri", ""),
            "candidate_ontology": candidate.get("source_ontology", ""),
        }

    def evaluate_matches(
        self,
        query_label: str,
        query_definition: str,
        candidates: list[dict],
        min_score: float = 0.2,
    ) -> list[dict]:
        """Evaluate and rank all candidates, filtering below min_score."""
        scored = []
        for c in candidates:
            evaluation = self.evaluate_match(query_label, query_definition, c)
            if evaluation["combined_score"] >= min_score:
                scored.append(evaluation)
        scored.sort(key=lambda x: x["combined_score"], reverse=True)
        return scored

    @staticmethod
    def _parse_bioportal_results(raw):
        results = []
        collection = raw.get("collection", [])
        for item in collection:
            results.append({
                "iri": item.get("@id", ""),
                "label": item.get("prefLabel", ""),
                "definition": item.get("definition", [""])[0] if item.get("definition") else "",
                "source_ontology": item.get("links", {}).get("ontology", "").split("/")[-1],
            })
        return results

    @staticmethod
    def _parse_ols_results(raw):
        results = []
        terms = raw.get("_embedded", {}).get("terms", [])
        for term in terms:
            results.append({
                "iri": term.get("iri", ""),
                "label": term.get("label", ""),
                "definition": term.get("description", [""])[0] if term.get("description") else "",
                "source_ontology": term.get("ontology_name", ""),
            })
        return results
