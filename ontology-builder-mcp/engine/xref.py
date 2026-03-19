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
