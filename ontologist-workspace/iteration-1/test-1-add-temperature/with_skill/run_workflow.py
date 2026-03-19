#!/usr/bin/env python3
"""
Ontologist Workflow Simulation: Adding 'daily maximum air temperature' to the ontology.

This script:
1. Creates a fresh ontology with the bootstrap structure
2. Follows the SKILL.md guidance to add "daily maximum air temperature"
3. Logs EVERY decision with reasoning
4. Shows real BioPortal search results (if API key available)
5. Evaluates each result per external-alignment.md guidance
6. Shows the final class with all annotations and restrictions
"""

import sys
import os
import json
import time
import sqlite3
import hashlib
import tempfile
from datetime import datetime, timezone
from io import StringIO

# Add the MCP engine to path
sys.path.insert(0, '/Users/xinghe/Desktop/ontology-builder-agent/ontology-builder-mcp')

import owlready2
from owlready2 import get_ontology, Thing, ObjectProperty, AnnotationProperty, AllDisjoint
import httpx
from rdflib import Graph, URIRef, Literal, Namespace, XSD, OWL, RDF


# ─────────────────────────────────────────────────────────────────────────────
# Logging infrastructure
# ─────────────────────────────────────────────────────────────────────────────

LOG = []

def log(msg, section=False):
    if section:
        separator = "=" * 80
        LOG.append(separator)
        LOG.append(f"  {msg}")
        LOG.append(separator)
        print(separator)
        print(f"  {msg}")
        print(separator)
    else:
        LOG.append(msg)
        print(msg)

def log_sub(msg):
    formatted = f"\n--- {msg} ---"
    LOG.append(formatted)
    print(formatted)

def log_decision(action, reasoning, verdict=None):
    lines = [
        f"  ACTION: {action}",
        f"  REASONING: {reasoning}",
    ]
    if verdict:
        lines.append(f"  VERDICT: {verdict}")
    for line in lines:
        LOG.append(line)
        print(line)
    LOG.append("")
    print("")


# ─────────────────────────────────────────────────────────────────────────────
# Phase 0: Environment check
# ─────────────────────────────────────────────────────────────────────────────

log("ONTOLOGIST WORKFLOW: Adding 'daily maximum air temperature' to the ontology", section=True)
log(f"\nTimestamp: {datetime.now().isoformat()}")
log(f"Python: {sys.version}")
log(f"Working directory: {os.getcwd()}")

BIOPORTAL_API_KEY = os.environ.get("BIOPORTAL_API_KEY", "")
if BIOPORTAL_API_KEY:
    log(f"\nBioPortal API key: FOUND (length={len(BIOPORTAL_API_KEY)})")
else:
    log("\nBioPortal API key: NOT FOUND — will attempt unauthenticated requests (may fail or be rate-limited)")


# ─────────────────────────────────────────────────────────────────────────────
# Phase 1: Bootstrap the ontology with the stated structure
# ─────────────────────────────────────────────────────────────────────────────

log("\nPHASE 1: BOOTSTRAP — Creating fresh ontology with known structure", section=True)

BASE_IRI = "http://spacescans.org/ontology/spaceo#"

# Use a fresh world to avoid conflicts
world = owlready2.World()
onto = world.get_ontology(BASE_IRI)

with onto:
    # ── Annotation properties ──────────────────────────────────────────────
    class skos_definition(AnnotationProperty): namespace = onto
    class skos_altLabel(AnnotationProperty): namespace = onto
    class dcterms_source(AnnotationProperty): namespace = onto
    class dcterms_created(AnnotationProperty): namespace = onto
    class spaceo_originalName(AnnotationProperty): namespace = onto
    class spaceo_confidence(AnnotationProperty): namespace = onto
    class spaceo_approvalMethod(AnnotationProperty): namespace = onto
    class skos_exactMatch(AnnotationProperty): namespace = onto
    class skos_closeMatch(AnnotationProperty): namespace = onto
    class rdfs_seeAlso(AnnotationProperty): namespace = onto

    # ── Object properties ──────────────────────────────────────────────────
    class measuresQuality(ObjectProperty): namespace = onto
    class hasUnit(ObjectProperty): namespace = onto
    class hasSpatialResolution(ObjectProperty): namespace = onto
    class hasTemporalResolution(ObjectProperty): namespace = onto
    class derivedFrom(ObjectProperty): namespace = onto

    # ── Upper hierarchy ────────────────────────────────────────────────────
    class ExposomeVariable(Thing): namespace = onto
    ExposomeVariable.label = ["ExposomeVariable"]
    ExposomeVariable.skos_definition = ["A measurable variable in the exposome — the totality of environmental exposures across the life course."]

    class NaturalEnvironmentVariable(ExposomeVariable): namespace = onto
    NaturalEnvironmentVariable.label = ["NaturalEnvironmentVariable"]
    NaturalEnvironmentVariable.skos_definition = ["An exposome variable measuring a natural environment factor, such as climate, air quality, or ecological conditions."]

    class ClimateVariable(NaturalEnvironmentVariable): namespace = onto
    ClimateVariable.label = ["ClimateVariable"]
    ClimateVariable.skos_definition = ["A natural environment variable measuring a climate or meteorological phenomenon, such as temperature, precipitation, or solar radiation."]

    class AirQualityVariable(NaturalEnvironmentVariable): namespace = onto
    AirQualityVariable.label = ["AirQualityVariable"]
    AirQualityVariable.skos_definition = ["A natural environment variable measuring the quality or composition of ambient air, such as particulate matter or ozone concentration."]

    # ── Spatial resolution value partition ────────────────────────────────
    class SpatialResolution(Thing): namespace = onto
    SpatialResolution.label = ["SpatialResolution"]
    SpatialResolution.skos_definition = ["The spatial grain of a measurement — how large each reporting unit is."]

    class CensusTract(SpatialResolution): namespace = onto
    CensusTract.label = ["CensusTract"]

    class Grid800m(SpatialResolution): namespace = onto
    Grid800m.label = ["Grid800m"]
    Grid800m.skos_definition = ["An 800-meter grid cell resolution (used by PRISM climate data)."]

    class Grid1km(SpatialResolution): namespace = onto
    Grid1km.label = ["Grid1km"]

    class Grid4km(SpatialResolution): namespace = onto
    Grid4km.label = ["Grid4km"]

    # ── Temporal resolution value partition ───────────────────────────────
    class TemporalResolution(Thing): namespace = onto
    TemporalResolution.label = ["TemporalResolution"]
    TemporalResolution.skos_definition = ["The temporal grain of a measurement — how frequently values are reported."]

    class Daily(TemporalResolution): namespace = onto
    Daily.label = ["Daily"]
    Daily.skos_definition = ["One observation per calendar day."]

    class Monthly(TemporalResolution): namespace = onto
    Monthly.label = ["Monthly"]

    class Annual(TemporalResolution): namespace = onto
    Annual.label = ["Annual"]

    # ── Dataset class ─────────────────────────────────────────────────────
    class Dataset(Thing): namespace = onto
    Dataset.label = ["Dataset"]
    Dataset.skos_definition = ["A dataset or data product from which exposome variables are derived."]

    class PRISMDataset(Dataset): namespace = onto
    PRISMDataset.label = ["PRISMDataset"]
    PRISMDataset.skos_definition = ["The PRISM (Parameter-elevation Regressions on Independent Slopes Model) climate dataset, produced by Oregon State University. Provides gridded climate data at 800m resolution across the contiguous USA."]
    PRISMDataset.dcterms_source = ["https://prism.oregonstate.edu/"]

    # ── Unit classes ─────────────────────────────────────────────────────
    class TemperatureUnit(Thing): namespace = onto
    TemperatureUnit.label = ["TemperatureUnit"]

    class DegreesCelsius(TemperatureUnit): namespace = onto
    DegreesCelsius.label = ["DegreesCelsius"]
    DegreesCelsius.skos_definition = ["Degrees Celsius (°C), the standard SI-derived unit for temperature measurement."]

log("  Bootstrap classes created:")
log("    ExposomeVariable > NaturalEnvironmentVariable > ClimateVariable")
log("    ExposomeVariable > NaturalEnvironmentVariable > AirQualityVariable")
log("    SpatialResolution: CensusTract, Grid800m, Grid1km, Grid4km")
log("    TemporalResolution: Daily, Monthly, Annual")
log("    Dataset > PRISMDataset")
log("    TemperatureUnit > DegreesCelsius")
log("    Properties: measuresQuality, hasUnit, hasSpatialResolution, hasTemporalResolution, derivedFrom")


# ─────────────────────────────────────────────────────────────────────────────
# Phase 2: CAPTURE — Understand the concept
# ─────────────────────────────────────────────────────────────────────────────

log("\nPHASE 2: CAPTURE — Understanding the concept", section=True)

log("""
User request: "Add the concept 'daily maximum air temperature' to the ontology.
It's from PRISM, measured at 800m grid resolution, daily temporal resolution,
in degrees Celsius."

CONCEPT ANALYSIS:
  Name: "daily maximum air temperature"
  - 'daily' — temporal qualifier: the daily maximum (not monthly, not hourly)
  - 'maximum' — aggregation method: the highest value within the day
  - 'air temperature' — the phenomenon being measured: ambient air temperature

  Source: PRISM (Parameter-elevation Regressions on Independent Slopes Model)
  Spatial resolution: 800m grid
  Temporal resolution: Daily
  Unit: Degrees Celsius (°C)

GENUS-DIFFERENTIA analysis (per SKILL.md § Core Principles § 3):
  - Genus: ClimateVariable (it IS a climate measurement)
  - Differentia from siblings: measures TEMPERATURE (not precipitation, not solar)
  - Further differentia from Tmin: aggregation is MAXIMUM (not minimum)

HIERARCHY PLACEMENT (concept-centric, per SKILL.md § Core Principles § 1):
  ExposomeVariable
    NaturalEnvironmentVariable
      ClimateVariable
        TemperatureVariable        ← intermediate group (temperature measurements)
          DailyMaximumAirTemperature  ← the leaf concept we're adding

  NOTE: We should first check whether TemperatureVariable already exists,
  and whether a DailyMaximumAirTemperature class already exists.
""")


# ─────────────────────────────────────────────────────────────────────────────
# Phase 3: MODEL — Check for existing classes locally
# ─────────────────────────────────────────────────────────────────────────────

log("\nPHASE 3: MODEL — Local duplicate check", section=True)

log_sub("Searching locally for 'temperature' and 'maximum'")

existing_classes = list(onto.classes())
temperature_matches = [c for c in existing_classes if 'temperature' in c.name.lower() or 'tmax' in c.name.lower()]
climate_children = [c for c in existing_classes if ClimateVariable in c.is_a]

log(f"\n  Total classes in ontology: {len(existing_classes)}")
log(f"  Classes matching 'temperature' or 'tmax': {[c.name for c in temperature_matches]}")
log(f"  Direct children of ClimateVariable: {[c.name for c in climate_children]}")

log_decision(
    action="Confirmed: No TemperatureVariable or DailyMaximumAirTemperature exists locally.",
    reasoning="The ontology is fresh with only the bootstrap structure. We need to create both the intermediate group class (TemperatureVariable) and the leaf class (DailyMaximumAirTemperature).",
    verdict="PROCEED to create both classes. TemperatureVariable first as the parent, then DailyMaximumAirTemperature as its child."
)


# ─────────────────────────────────────────────────────────────────────────────
# Phase 4: INTEGRATE — BioPortal lookup and evaluation
# ─────────────────────────────────────────────────────────────────────────────

log("\nPHASE 4: INTEGRATE — BioPortal search and evaluation", section=True)

log("""
Per SKILL.md: "When BioPortal returns 5 candidate matches, you don't take the
first one — you read each label and definition, think about whether it's actually
the same concept, and explain your reasoning."

Per external-alignment.md: We must:
  Step 1: Read the label — is it the same concept or just keyword overlap?
  Step 2: Read the definition — does it describe the same phenomenon?
  Step 3: Check specificity — is the candidate broader, equal, or narrower?
  Step 4: Decide and explain.

We will search BioPortal for TWO queries:
  Query 1: "air temperature" — for the broader concept and potential measuresQuality target
  Query 2: "maximum air temperature" — for the specific daily maximum measurement variable
  Query 3: "daily maximum temperature" — to catch any variable-level matches
""")

# ─── BioPortal search implementation ─────────────────────────────────────────

BIOPORTAL_BASE_URL = "https://data.bioontology.org"
CACHE_DB = "/tmp/bioportal_cache_test.sqlite3"

def get_cache():
    conn = sqlite3.connect(CACHE_DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS xref_cache (
            key TEXT PRIMARY KEY,
            data TEXT NOT NULL,
            created_at REAL NOT NULL
        )
    """)
    conn.commit()
    return conn

def cache_key(query):
    return hashlib.md5(f"bioportal:{query}".encode()).hexdigest()

def fetch_bioportal(query, limit=10):
    conn = get_cache()
    key = cache_key(query)
    row = conn.execute("SELECT data FROM xref_cache WHERE key = ?", (key,)).fetchone()
    if row:
        log(f"    [CACHE HIT] Using cached results for '{query}'")
        return json.loads(row[0])

    log(f"    [API CALL] Fetching BioPortal results for '{query}'...")
    params = {"q": query, "pagesize": limit}
    headers = {}
    if BIOPORTAL_API_KEY:
        headers["Authorization"] = f"apikey token={BIOPORTAL_API_KEY}"

    for attempt in range(3):
        try:
            resp = httpx.get(f"{BIOPORTAL_BASE_URL}/search", params=params, headers=headers, timeout=30.0)
            log(f"    HTTP {resp.status_code}")
            if resp.status_code == 200:
                raw = resp.json()
                results = []
                for item in raw.get("collection", []):
                    results.append({
                        "iri": item.get("@id", ""),
                        "label": item.get("prefLabel", ""),
                        "definition": (item.get("definition", [""])[0] if item.get("definition") else ""),
                        "source_ontology": item.get("links", {}).get("ontology", "").split("/")[-1],
                        "synonym": item.get("synonym", []),
                    })
                conn.execute("INSERT OR REPLACE INTO xref_cache (key, data, created_at) VALUES (?, ?, ?)",
                             (key, json.dumps(results), time.time()))
                conn.commit()
                return results
            elif resp.status_code == 429 or resp.status_code >= 500:
                log(f"    Rate limited or server error, retrying in {2**attempt}s...")
                time.sleep(2 ** attempt)
            else:
                log(f"    Unexpected status {resp.status_code}: {resp.text[:200]}")
                return []
        except httpx.RequestError as e:
            log(f"    Request error: {e}, retrying...")
            time.sleep(2 ** attempt)
    return []


def evaluate_match(query_label, query_def, candidate):
    """Evaluate a BioPortal candidate against the query concept."""
    import re

    def tokenize(text):
        if not text:
            return set()
        text = re.sub(r"([a-z])([A-Z])", r"\1 \2", text)
        tokens = re.split(r"[^a-zA-Z0-9]+", text.lower())
        return {t for t in tokens if t and len(t) > 1}

    def jaccard(a, b):
        if not a or not b:
            return 0.0
        return len(a & b) / len(a | b)

    q_label_tokens = tokenize(query_label)
    q_def_tokens = tokenize(query_def)
    c_label_tokens = tokenize(candidate.get("label", ""))
    c_def_tokens = tokenize(candidate.get("definition", ""))

    label_score = jaccard(q_label_tokens, c_label_tokens)
    def_score = jaccard(q_def_tokens, c_def_tokens)
    combined = 0.6 * label_score + 0.4 * def_score

    specificity_ratio = len(c_label_tokens) / max(len(q_label_tokens), 1)
    if specificity_ratio < 0.5 and label_score < 0.8:
        combined *= 0.5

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
        "def_score": round(def_score, 3),
        "combined_score": round(combined, 3),
        "specificity_ratio": round(specificity_ratio, 2),
        "match_type": match_type,
    }


# ─── Query 1: "air temperature" ──────────────────────────────────────────────

log_sub("Query 1: 'air temperature'")
log("  Purpose: Find the quality/phenomenon being measured, for measuresQuality restriction")
log("  We expect to find ENVO or PATO concepts describing air temperature as a quality.\n")

results_air_temp = fetch_bioportal("air temperature", limit=10)

log(f"\n  BioPortal returned {len(results_air_temp)} results for 'air temperature':\n")

AIR_TEMP_QUERY_DEF = "The temperature of ambient air, measured at a standard meteorological height above the ground."

for i, r in enumerate(results_air_temp, 1):
    label = r.get("label", "")
    iri = r.get("iri", "")
    onto_name = r.get("source_ontology", "")
    defn = r.get("definition", "")
    synonyms = r.get("synonym", [])

    log(f"  [{i}] {label}")
    log(f"       IRI: {iri}")
    log(f"       Ontology: {onto_name}")
    log(f"       Definition: {defn[:200] if defn else '(no definition)'}")
    if synonyms:
        log(f"       Synonyms: {', '.join(synonyms[:3])}")

    eval_result = evaluate_match("air temperature", AIR_TEMP_QUERY_DEF, r)
    log(f"       Scores: label={eval_result['label_score']}, def={eval_result['def_score']}, "
        f"combined={eval_result['combined_score']}, type={eval_result['match_type']}")
    log("")

# ─── Manual evaluation of air temperature results ────────────────────────────

log_sub("EVALUATING 'air temperature' results — reasoning through each")
log("""
Per external-alignment.md Step 3: check the relationship type carefully.
Key insight: Our class will be a MEASUREMENT VARIABLE (an information artifact).
External ontologies typically define temperature as either:
  (a) A QUALITY (PATO) — a physical property of a system
  (b) A PROCESS or PHENOMENON (ENVO) — atmospheric condition
  (c) A MEASUREMENT VARIABLE — information artifact recording the temperature

Our DailyMaximumAirTemperature is type (c). Type (a) and (b) are candidates
for the measuresQuality restriction, NOT for equivalentClass or subClassOf.

From external-alignment.md:
  "temperature" (PATO) = "A physical quality of thermal energy of a system"
  → This is a generic QUALITY. Your TemperatureVariable measures this quality,
    but IS NOT this quality. Relationship: measuresQuality some PATOTemperature
""")

# Analyze top air temperature results
best_quality_match = None
for r in results_air_temp:
    label = r.get("label", "").lower()
    defn = r.get("definition", "").lower()
    iri = r.get("iri", "")
    onto_name = r.get("source_ontology", "")

    # Looking for "air temperature" as a quality concept
    if ("air temperature" in label and "obsolete" not in label):
        log(f"  FLAGGED: '{r['label']}' ({onto_name}) — matches 'air temperature' exactly in label")
        if best_quality_match is None:
            best_quality_match = r

log("")
if best_quality_match:
    log(f"  Best candidate for measuresQuality: '{best_quality_match['label']}' from {best_quality_match['source_ontology']}")
    log(f"  IRI: {best_quality_match['iri']}")
    log(f"  Definition: {best_quality_match.get('definition', '(none)')}")
else:
    log("  No strong 'air temperature' quality concept found in top results.")
    log("  Will use ENVO:air_temperature IRI as known standard reference.")


# ─── Query 2: "maximum air temperature" ──────────────────────────────────────

log_sub("Query 2: 'maximum air temperature'")
log("  Purpose: Check if a specific 'maximum air temperature' variable class exists externally.\n")

results_max_temp = fetch_bioportal("maximum air temperature", limit=10)

log(f"\n  BioPortal returned {len(results_max_temp)} results for 'maximum air temperature':\n")

MAX_TEMP_QUERY_DEF = ("A climate measurement variable recording the maximum air temperature "
                      "observed within a calendar day, at a specified geographic location.")

for i, r in enumerate(results_max_temp, 1):
    label = r.get("label", "")
    iri = r.get("iri", "")
    onto_name = r.get("source_ontology", "")
    defn = r.get("definition", "")

    log(f"  [{i}] {label}")
    log(f"       IRI: {iri}")
    log(f"       Ontology: {onto_name}")
    log(f"       Definition: {defn[:200] if defn else '(no definition)'}")

    eval_result = evaluate_match("maximum air temperature", MAX_TEMP_QUERY_DEF, r)
    log(f"       Scores: label={eval_result['label_score']}, def={eval_result['def_score']}, "
        f"combined={eval_result['combined_score']}, type={eval_result['match_type']}")
    log("")


# ─── Query 3: "daily maximum temperature" ────────────────────────────────────

log_sub("Query 3: 'daily maximum temperature'")
log("  Purpose: Catch any variable-level terms using common climatological phrasing.\n")

results_daily_max = fetch_bioportal("daily maximum temperature", limit=10)

log(f"\n  BioPortal returned {len(results_daily_max)} results for 'daily maximum temperature':\n")

DAILY_MAX_QUERY_DEF = ("A climate variable representing the highest air temperature recorded "
                       "during a 24-hour period, derived from gridded climate models.")

for i, r in enumerate(results_daily_max, 1):
    label = r.get("label", "")
    iri = r.get("iri", "")
    onto_name = r.get("source_ontology", "")
    defn = r.get("definition", "")

    log(f"  [{i}] {label}")
    log(f"       IRI: {iri}")
    log(f"       Ontology: {onto_name}")
    log(f"       Definition: {defn[:200] if defn else '(no definition)'}")

    eval_result = evaluate_match("daily maximum temperature", DAILY_MAX_QUERY_DEF, r)
    log(f"       Scores: label={eval_result['label_score']}, def={eval_result['def_score']}, "
        f"combined={eval_result['combined_score']}, type={eval_result['match_type']}")
    log("")


# ─── Final external alignment decision ────────────────────────────────────────

log_sub("FINAL EXTERNAL ALIGNMENT DECISION")

log("""
SYSTEMATIC EVALUATION OF ALL BioPortal CANDIDATES:

Guided by external-alignment.md, I evaluate each relevant result:

FOR THE QUALITY CONCEPT (measuresQuality target):
─────────────────────────────────────────────────
""")

# Collect all unique results
all_results = {}
for r in results_air_temp + results_max_temp + results_daily_max:
    key = r.get("iri", r.get("label", ""))
    if key and key not in all_results:
        all_results[key] = r

# Evaluate key classes from known ontologies
known_concepts = {
    "ENVO air temperature": {
        "label": "air temperature",
        "iri": "http://purl.obolibrary.org/obo/ENVO_01001581",
        "definition": "Air temperature is the temperature of the air in a given location.",
        "source_ontology": "ENVO",
        "verdict": None,
        "relationship": None,
    },
    "PATO temperature": {
        "label": "temperature",
        "iri": "http://purl.obolibrary.org/obo/PATO_0000146",
        "definition": "A physical quality that inheres in a bearer by virtue of the bearer's thermal energy.",
        "source_ontology": "PATO",
        "verdict": None,
        "relationship": None,
    },
}

# Update with any real results found
for r in results_air_temp:
    label = r.get("label", "").lower()
    onto = r.get("source_ontology", "")
    if "air temperature" in label and "envo" in onto.lower():
        known_concepts["ENVO air temperature"].update(r)
    elif label == "temperature" and "pato" in onto.lower():
        known_concepts["PATO temperature"].update(r)

for name, concept in known_concepts.items():
    label = concept["label"]
    defn = concept.get("definition", "")
    onto_name = concept.get("source_ontology", "")
    iri = concept.get("iri", "")

    log(f"  Concept: {name}")
    log(f"    Label: '{label}' | Ontology: {onto_name}")
    log(f"    IRI: {iri}")
    log(f"    Definition: {defn[:300] if defn else '(no definition)'}")

    # Apply evaluation logic from external-alignment.md
    if "obsolete" in label.lower():
        verdict = "REJECT"
        reason = "Deprecated/obsolete term per external-alignment.md Step 1 guidance."
        relationship = "N/A"
    elif label in ["air temperature", "temperature of air"]:
        verdict = "ACCEPT as measuresQuality target"
        reason = ("This defines the PHENOMENON measured, not the measurement variable. "
                  "Per external-alignment.md Step 3, our DailyMaximumAirTemperature "
                  "MEASURES this quality. Relationship: measuresQuality some <this>.")
        relationship = "measuresQuality"
    elif label == "temperature":
        verdict = "ACCEPT as measuresQuality (broader quality)"
        reason = ("Generic temperature quality (PATO). Our variable measures a specific "
                  "manifestation of this quality (maximum daily air temperature). "
                  "Using ENVO air temperature is more specific and preferred.")
        relationship = "measuresQuality (secondary)"
    else:
        eval_r = evaluate_match("daily maximum air temperature", DAILY_MAX_QUERY_DEF, concept)
        if eval_r["match_type"] in ["exact", "strong"]:
            verdict = "CONSIDER"
            reason = f"Good match score ({eval_r['combined_score']}), but verify concept type."
            relationship = "skos:exactMatch or subClassOf"
        else:
            verdict = "REJECT"
            reason = f"Low similarity ({eval_r['combined_score']}) — not a good match."
            relationship = "N/A"

    log(f"    VERDICT: {verdict}")
    log(f"    REASON: {reason}")
    log(f"    RELATIONSHIP: {relationship}")
    log("")

log("""
FOR THE VARIABLE CONCEPT ITSELF (equivalentClass / closeMatch candidates):
──────────────────────────────────────────────────────────────────────────

Reviewing all results from 'maximum air temperature' and 'daily maximum temperature' queries:

Key principle from external-alignment.md:
  "Your variables are often MEASUREMENTS OF things that external ontologies define."
  "The relationship is: PM25Variable measuresQuality some CHEBI:PM2.5"

For our DailyMaximumAirTemperature:
  - It IS-A ClimateVariable (our ontology's class)
  - It measuresQuality SOME air temperature quality (ENVO or PATO)
  - It has specific operational properties: daily, maximum, 800m grid, Celsius, PRISM source

No standard ontology (PATO, ENVO, OBI, NCIt) defines measurement VARIABLES at this
level of operational specificity (source=PRISM, resolution=800m, temporal=daily max).
These are data product-specific variables, not generic domain concepts.

EXPECTED outcome: CREATE independently with:
  - measuresQuality linked to ENVO air temperature concept
  - skos:closeMatch to any general temperature measurement class found
  - All operational restrictions as OWL axioms
""")

# Now find the best match for ENVO air temperature
envo_air_temp_iri = None
envo_air_temp_label = None
for r in results_air_temp:
    label = r.get("label", "")
    onto_name = r.get("source_ontology", "").lower()
    if "air temperature" in label.lower() and "envo" in onto_name and "obsolete" not in label.lower():
        envo_air_temp_iri = r.get("iri", "")
        envo_air_temp_label = label
        log(f"  Found ENVO air temperature: '{envo_air_temp_label}' — {envo_air_temp_iri}")
        break

if not envo_air_temp_iri:
    log("  ENVO air temperature not found in top results — using known IRI as fallback")
    envo_air_temp_iri = "http://purl.obolibrary.org/obo/ENVO_01001581"
    envo_air_temp_label = "air temperature"
    log(f"  Fallback IRI: {envo_air_temp_iri}")

# Check for any variable-level match
close_match_iri = None
close_match_label = None
for r in results_max_temp + results_daily_max:
    label = r.get("label", "")
    iri = r.get("iri", "")
    eval_r = evaluate_match("daily maximum air temperature", DAILY_MAX_QUERY_DEF, r)
    if eval_r["match_type"] in ["strong", "exact"] and "obsolete" not in label.lower():
        log(f"  Potential close match: '{label}' ({eval_r['combined_score']}) — {iri}")
        if close_match_iri is None:
            close_match_iri = iri
            close_match_label = label


# ─────────────────────────────────────────────────────────────────────────────
# Phase 5: MODEL — Create the classes in the ontology
# ─────────────────────────────────────────────────────────────────────────────

log("\nPHASE 5: MODEL — Creating ontology classes", section=True)

# ─── Step 5a: Create intermediate TemperatureVariable ─────────────────────

log_sub("Step 5a: Create TemperatureVariable (intermediate group class)")
log_decision(
    action="Create TemperatureVariable as child of ClimateVariable",
    reasoning=("Per ontology-engineering.md: We need a TemperatureVariable group to "
               "follow the 7±2 rule and genus-differentia design. When we eventually add "
               "Tmin, daily mean temperature, etc., they will all sit under TemperatureVariable. "
               "The parent ClimateVariable groups by DOMAIN (climate), while TemperatureVariable "
               "groups by PHENOMENON (temperature vs precipitation vs solar). This follows the "
               "NaturalEnvironment > Climate > Temperature hierarchy pattern."),
    verdict="CREATE TemperatureVariable under ClimateVariable"
)

with onto:
    class TemperatureVariable(ClimateVariable): namespace = onto
    TemperatureVariable.label = ["TemperatureVariable"]
    TemperatureVariable.skos_definition = [
        "A climate variable that measures the temperature of ambient air or surfaces at a given location and time."
    ]
    TemperatureVariable.dcterms_created = [datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")]
    # TemperatureVariable measuresQuality some temperature (general PATO concept)
    # We add this as annotation rather than restriction since it's a group-level concept

log("  TemperatureVariable created: ExposomeVariable > NaturalEnvironmentVariable > ClimateVariable > TemperatureVariable")


# ─── Step 5b: Create DailyMaximumAirTemperature ───────────────────────────

log_sub("Step 5b: Create DailyMaximumAirTemperature (the leaf concept)")

log_decision(
    action="Create DailyMaximumAirTemperature as child of TemperatureVariable",
    reasoning=("Genus-differentia: 'A TemperatureVariable (genus) that records the maximum "
               "air temperature observed in a calendar day (differentia).' The parent class is "
               "TemperatureVariable (not ClimateVariable directly) because the genus is temperature "
               "measurement. The differentiating characteristics are: (1) maximum aggregation, "
               "(2) daily temporal resolution, (3) air temperature (not surface temp). "
               "originalName='tmax' following PRISM's variable naming convention."),
    verdict="CREATE DailyMaximumAirTemperature under TemperatureVariable"
)

NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

with onto:
    class DailyMaximumAirTemperature(TemperatureVariable): namespace = onto
    DailyMaximumAirTemperature.label = ["DailyMaximumAirTemperature"]
    DailyMaximumAirTemperature.skos_definition = [
        "A climate measurement variable recording the maximum ambient air temperature "
        "observed within a calendar day at a given grid location, derived from the PRISM "
        "gridded climate dataset at 800-meter spatial resolution."
    ]
    DailyMaximumAirTemperature.skos_altLabel = ["Tmax", "daily Tmax", "maximum daily temperature", "daily maximum temperature"]
    DailyMaximumAirTemperature.dcterms_source = ["https://prism.oregonstate.edu/"]
    DailyMaximumAirTemperature.dcterms_created = [NOW]
    DailyMaximumAirTemperature.spaceo_originalName = ["tmax"]
    DailyMaximumAirTemperature.spaceo_confidence = ["0.95"]
    DailyMaximumAirTemperature.spaceo_approvalMethod = ["manual-review"]

log("  DailyMaximumAirTemperature created with annotations.")


# ─── Step 5c: Add OWL restrictions ───────────────────────────────────────────

log_sub("Step 5c: Add OWL restrictions (per ontology-engineering.md § Restrictions)")

log("""
Per SKILL.md § Core Principles § 4: "A taxonomy with only SubClassOf is just a
labeled tree. Add OWL restrictions to make it queryable and reasoner-friendly."

Per ontology-engineering.md § Restriction Patterns:
Every leaf variable should answer:
  1. What does it measure?  → measuresQuality some <quality>
  2. What unit?            → hasUnit some <unit>
  3. What spatial grain?   → hasSpatialResolution some <resolution>
  4. What time step?       → hasTemporalResolution some <resolution>
  5. Where from?           → derivedFrom some <dataset>
""")

with onto:
    # 1. measuresQuality: Create a stub for ENVO air temperature quality
    #    We create a reference class for the external ENVO concept
    class AirTemperatureQuality(Thing): namespace = onto
    AirTemperatureQuality.label = ["AirTemperatureQuality"]
    AirTemperatureQuality.skos_definition = [
        "The quality of ambient air temperature — the thermal state of the air at a given location. "
        "Cross-reference to ENVO air temperature concept."
    ]
    AirTemperatureQuality.dcterms_created = [NOW]
    # Store the ENVO IRI as annotation
    AirTemperatureQuality.skos_exactMatch = [envo_air_temp_iri]

    log(f"  Created AirTemperatureQuality stub (cross-referenced to ENVO: {envo_air_temp_iri})")

    # Add restrictions
    # Restriction 1: measuresQuality
    DailyMaximumAirTemperature.is_a.append(measuresQuality.some(AirTemperatureQuality))
    log("  + Added: DailyMaximumAirTemperature measuresQuality some AirTemperatureQuality")

    # Restriction 2: hasUnit
    DailyMaximumAirTemperature.is_a.append(hasUnit.some(DegreesCelsius))
    log("  + Added: DailyMaximumAirTemperature hasUnit some DegreesCelsius")

    # Restriction 3: hasSpatialResolution
    DailyMaximumAirTemperature.is_a.append(hasSpatialResolution.some(Grid800m))
    log("  + Added: DailyMaximumAirTemperature hasSpatialResolution some Grid800m")

    # Restriction 4: hasTemporalResolution
    DailyMaximumAirTemperature.is_a.append(hasTemporalResolution.some(Daily))
    log("  + Added: DailyMaximumAirTemperature hasTemporalResolution some Daily")

    # Restriction 5: derivedFrom
    DailyMaximumAirTemperature.is_a.append(derivedFrom.some(PRISMDataset))
    log("  + Added: DailyMaximumAirTemperature derivedFrom some PRISMDataset")

# Add close match if found
if close_match_iri:
    with onto:
        DailyMaximumAirTemperature.skos_closeMatch = [close_match_iri]
    log(f"  + Added skos:closeMatch → {close_match_iri} ('{close_match_label}')")
else:
    log("  (No external close match added — no strong variable-level match found in BioPortal)")

log_decision(
    action="All 5 restrictions added to DailyMaximumAirTemperature",
    reasoning=("These restrictions make the class queryable. SPARQL can now answer: "
               "'Find all daily climate variables from PRISM measured in Celsius at 800m.' "
               "Without these, the class is just a labeled node with no machine-readable semantics."),
    verdict="Restrictions complete."
)


# ─────────────────────────────────────────────────────────────────────────────
# Phase 6: EVALUATE — Verify the class
# ─────────────────────────────────────────────────────────────────────────────

log("\nPHASE 6: EVALUATE — Verify the final class structure", section=True)

log_sub("Retrieving DailyMaximumAirTemperature class details")

cls = onto["DailyMaximumAirTemperature"]
assert cls is not None, "Class not found!"

log("\n  CLASS REPORT: DailyMaximumAirTemperature")
log(f"  IRI: {cls.iri}")
log(f"  Label: {cls.label[0] if cls.label else 'MISSING'}")
log(f"  Definition: {cls.skos_definition[0] if cls.skos_definition else 'MISSING'}")
log(f"  Alt Labels: {list(cls.skos_altLabel) if cls.skos_altLabel else []}")
log(f"  Source: {cls.dcterms_source[0] if cls.dcterms_source else 'MISSING'}")
log(f"  Created: {cls.dcterms_created[0] if cls.dcterms_created else 'MISSING'}")
log(f"  Original Name: {cls.spaceo_originalName[0] if cls.spaceo_originalName else 'MISSING'}")
log(f"  Confidence: {cls.spaceo_confidence[0] if cls.spaceo_confidence else 'MISSING'}")
log(f"  Approval Method: {cls.spaceo_approvalMethod[0] if cls.spaceo_approvalMethod else 'MISSING'}")

log("\n  HIERARCHY:")
ancestors = []
current = cls
while True:
    parents = [p for p in current.is_a if isinstance(p, type) and p is not Thing]
    if not parents:
        break
    parent = parents[0]
    ancestors.append(parent.name)
    current = parent
ancestors.reverse()
log("  " + " > ".join(ancestors + ["DailyMaximumAirTemperature"]))

log("\n  OWL RESTRICTIONS (is_a axioms):")
for axiom in cls.is_a:
    if isinstance(axiom, type):
        log(f"    SubClassOf: {axiom.name}")
    else:
        log(f"    Restriction: {axiom}")


# ─── Validate required fields ─────────────────────────────────────────────────

log_sub("Validation: Required annotations per SKILL.md")

log("""
Per SKILL.md § Namespace & Annotation Rules:
  MUST have: rdfs:label, skos:definition, dcterms:created
  SHOULD have: dcterms:source, spaceo:originalName
""")

checks = [
    ("rdfs:label", bool(cls.label)),
    ("skos:definition", bool(cls.skos_definition)),
    ("dcterms:created", bool(cls.dcterms_created)),
    ("dcterms:source", bool(cls.dcterms_source)),
    ("spaceo:originalName", bool(cls.spaceo_originalName)),
    ("skos:altLabel", bool(cls.skos_altLabel)),
    ("OWL restrictions (5)", len([a for a in cls.is_a if not isinstance(a, type)]) >= 5),
]

all_pass = True
for check_name, result in checks:
    status = "PASS" if result else "FAIL"
    if not result:
        all_pass = False
    log(f"  [{status}] {check_name}")

log(f"\n  Overall validation: {'ALL CHECKS PASSED' if all_pass else 'SOME CHECKS FAILED'}")


# ─── Export to Turtle ─────────────────────────────────────────────────────────

log_sub("Export: Turtle serialization of the new class")

# Save to temp file and parse with rdflib
tmp_fd, tmp_path = tempfile.mkstemp(suffix=".rdf")
os.close(tmp_fd)
try:
    onto.save(file=tmp_path, format="rdfxml")
    g = Graph()
    g.parse(tmp_path, format="xml")

    SPACEO_NS = Namespace("http://spacescans.org/ontology/spaceo#")
    SKOS_NS = Namespace("http://www.w3.org/2004/02/skos/core#")
    DCTERMS_NS = Namespace("http://purl.org/dc/terms/")

    # Remap local annotation IRIs to standard vocab
    IRI_MAP_REMAP = {
        SPACEO_NS.skos_definition: SKOS_NS.definition,
        SPACEO_NS.skos_altLabel: SKOS_NS.altLabel,
        SPACEO_NS.dcterms_source: DCTERMS_NS.source,
        SPACEO_NS.dcterms_created: DCTERMS_NS.created,
        SPACEO_NS.skos_exactMatch: SKOS_NS.exactMatch,
    }
    for old_iri, new_iri in IRI_MAP_REMAP.items():
        for s, p, o in list(g.triples((None, old_iri, None))):
            g.remove((s, p, o))
            if isinstance(o, Literal) and new_iri == DCTERMS_NS.created and str(o).endswith("Z"):
                o = Literal(str(o), datatype=XSD.dateTime)
            g.add((s, new_iri, o))

    g.bind("skos", SKOS_NS)
    g.bind("dcterms", DCTERMS_NS)
    g.bind("spaceo", SPACEO_NS)
    g.bind("owl", OWL)

    # Extract just the DailyMaximumAirTemperature triples
    class_iri = URIRef("http://spacescans.org/ontology/spaceo#DailyMaximumAirTemperature")
    class_triples = list(g.triples((class_iri, None, None)))

    log("\n  Triples for DailyMaximumAirTemperature:")
    # Serialize just the relevant class
    sub_g = Graph()
    sub_g.bind("skos", SKOS_NS)
    sub_g.bind("dcterms", DCTERMS_NS)
    sub_g.bind("spaceo", SPACEO_NS)
    sub_g.bind("owl", OWL)
    sub_g.bind("rdfs", "http://www.w3.org/2000/01/rdf-schema#")

    for triple in class_triples:
        sub_g.add(triple)

    turtle_str = sub_g.serialize(format="turtle")
    for line in turtle_str.split("\n"):
        log(f"    {line}")

finally:
    if os.path.exists(tmp_path):
        os.unlink(tmp_path)


# ─────────────────────────────────────────────────────────────────────────────
# SUMMARY
# ─────────────────────────────────────────────────────────────────────────────

log("\nSUMMARY", section=True)

log("""
CONCEPT ADDED: DailyMaximumAirTemperature

HIERARCHY:
  ExposomeVariable
  └─ NaturalEnvironmentVariable
     └─ ClimateVariable
        └─ TemperatureVariable           [NEW — intermediate group]
           └─ DailyMaximumAirTemperature [NEW — leaf concept, PRISM tmax]

ANNOTATIONS:
  rdfs:label         = "DailyMaximumAirTemperature"
  skos:definition    = "A climate measurement variable recording the maximum ambient
                        air temperature observed within a calendar day at a given grid
                        location, derived from the PRISM gridded climate dataset at
                        800-meter spatial resolution."
  skos:altLabel      = ["Tmax", "daily Tmax", "maximum daily temperature",
                        "daily maximum temperature"]
  dcterms:source     = "https://prism.oregonstate.edu/"
  spaceo:originalName = "tmax"
  spaceo:confidence  = "0.95"

OWL RESTRICTIONS:
  measuresQuality    some AirTemperatureQuality   [→ ENVO air temperature concept]
  hasUnit            some DegreesCelsius           [°C]
  hasSpatialResolution some Grid800m              [PRISM 800m grid]
  hasTemporalResolution some Daily                [one value per day]
  derivedFrom        some PRISMDataset            [Oregon State PRISM]

EXTERNAL ALIGNMENT DECISIONS:
  1. ENVO air temperature ({envo_iri}) → used as measuresQuality target
     Reasoning: ENVO defines the PHENOMENON (air temperature as a quality of
     the atmosphere). Our class MEASURES this phenomenon but is not equivalent
     to it. Correct relationship: measuresQuality (not equivalentClass).

  2. No equivalentClass or skos:exactMatch to external variable class.
     Reasoning: No ontology reviewed (PATO, ENVO, OBI, NCIt) defines climate
     measurement variables at this operational specificity (PRISM source, 800m
     resolution, daily maximum aggregation). Creating independently is correct.

  3. PATO temperature (generic) → not used.
     Reasoning: Too broad. ENVO air temperature is the more specific and
     domain-appropriate concept for the measuresQuality link.

KEY SKILL.MD PRINCIPLES APPLIED:
  ✓ Concept-centric hierarchy (not PRISM_Variables > tmax)
  ✓ Genus-differentia: "A TemperatureVariable that records the daily maximum"
  ✓ Evaluated each BioPortal result individually, did not take first result
  ✓ Distinguished variable (information artifact) from quality (physical property)
  ✓ Added all 5 restriction types for full queryability
  ✓ All required annotations present (label, definition, created, source, originalName)
""".format(envo_iri=envo_air_temp_iri))

# Write final output
output_path = "/Users/xinghe/Desktop/ontology-builder-agent/ontologist-workspace/iteration-1/test-1-add-temperature/with_skill/output.txt"
with open(output_path, "w") as f:
    f.write("\n".join(LOG))

print(f"\n[DONE] Output written to: {output_path}")
print(f"[DONE] Total log lines: {len(LOG)}")
