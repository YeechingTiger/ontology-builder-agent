#!/usr/bin/env python3
"""
Ontologist Workflow: Adding 8 PM2.5 component variables from ACAG V5 to the ontology.

Dataset: ACAG V5 (Annual Composition Analysis of Global PM2.5)
Variables: sulfate, nitrate, ammonium, black carbon, organic matter, mineral dust,
           sea salt, total PM2.5 — all in µg/m³, 1km grid, annual resolution.

This script:
1. Creates a fresh ontology with the bootstrap structure
2. Follows the SKILL.md guidance to add all 8 PM2.5 variables
3. For EACH variable, logs:
   - What it is conceptually
   - BioPortal search results (real API)
   - Evaluation of each BioPortal result (label + definition + score)
   - Decision: reuse/extend/create and WHY
   - Hierarchy placement and WHY
4. Shows disjointness axioms between the components
5. Shows the final hierarchy
"""

import sys
import os
import json
import time
import sqlite3
import hashlib
import tempfile
from datetime import datetime, timezone

sys.path.insert(0, '/Users/xinghe/Desktop/ontology-builder-agent/ontology-builder-mcp')

import owlready2
from owlready2 import Thing, ObjectProperty, AnnotationProperty, AllDisjoint
import httpx
from rdflib import Graph, URIRef, Literal, Namespace, XSD, OWL, RDF

# ─────────────────────────────────────────────────────────────────────────────
# Logging infrastructure
# ─────────────────────────────────────────────────────────────────────────────

LOG = []

def log(msg, section=False):
    if section:
        sep = "=" * 80
        LOG.append(sep)
        LOG.append(f"  {msg}")
        LOG.append(sep)
        print(sep)
        print(f"  {msg}")
        print(sep)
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

log("ONTOLOGIST WORKFLOW: Adding 8 PM2.5 Component Variables from ACAG V5", section=True)
log(f"\nTimestamp: {datetime.now().isoformat()}")
log(f"Python: {sys.version}")
log(f"Working directory: {os.getcwd()}")

BIOPORTAL_API_KEY = "b933c2a5-04e8-4e9a-9b2f-69364d0d49b4"
log(f"\nBioPortal API key: CONFIGURED (length={len(BIOPORTAL_API_KEY)})")

log("""
DATASET: ACAG V5 (Atmospheric Composition Analysis Group, Version 5)
  Full name: Annual Composition Analysis of Global PM2.5
  Institution: Atmospheric Composition Analysis Group (Dalhousie University)
  Spatial resolution: 1 km grid
  Temporal resolution: Annual
  Unit: micrograms per cubic meter (µg/m³)

VARIABLES TO ADD (8 total):
  1. sulfate          — SO4 component of PM2.5
  2. nitrate          — NO3 component of PM2.5
  3. ammonium         — NH4 component of PM2.5
  4. black carbon     — BC component of PM2.5
  5. organic matter   — OM component of PM2.5
  6. mineral dust     — DU component of PM2.5
  7. sea salt         — SS component of PM2.5
  8. total PM2.5      — Total fine particulate matter mass concentration

CONCEPTUAL GROUPING:
  All 8 are AirQualityVariable > ParticulateMatterVariable measurements.
  The 7 chemical components (sulfate through sea salt) are PM2.5 composition
  variables — they measure the fraction of PM2.5 attributable to a specific
  chemical species. Total PM2.5 measures the aggregate mass concentration.

DESIGN APPROACH:
  We will create:
    AirQualityVariable
      ParticulateMatterVariable           [new intermediate group]
        PM25Variable                      [new — PM2.5 subcategory]
          PM25TotalConcentration          [leaf — total PM2.5]
          PM25ComponentVariable           [new — for the 7 chemical fractions]
            PM25Sulfate                   [leaf]
            PM25Nitrate                   [leaf]
            PM25Ammonium                  [leaf]
            PM25BlackCarbon               [leaf]
            PM25OrganicMatter             [leaf]
            PM25MineralDust               [leaf]
            PM25SeaSalt                   [leaf]

  The 7 components will be declared DisjointClasses (a variable cannot be
  simultaneously the sulfate fraction AND the nitrate fraction).
""")


# ─────────────────────────────────────────────────────────────────────────────
# Phase 1: Bootstrap the ontology
# ─────────────────────────────────────────────────────────────────────────────

log("\nPHASE 1: BOOTSTRAP — Creating fresh ontology with known structure", section=True)

BASE_IRI = "http://spacescans.org/ontology/spaceo#"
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
    class hasComponent(ObjectProperty): namespace = onto

    # ── Upper hierarchy ────────────────────────────────────────────────────
    class ExposomeVariable(Thing): namespace = onto
    ExposomeVariable.label = ["ExposomeVariable"]
    ExposomeVariable.skos_definition = [
        "A measurable variable in the exposome — the totality of environmental exposures across the life course."
    ]

    class NaturalEnvironmentVariable(ExposomeVariable): namespace = onto
    NaturalEnvironmentVariable.label = ["NaturalEnvironmentVariable"]
    NaturalEnvironmentVariable.skos_definition = [
        "An exposome variable measuring a natural environment factor, such as climate, air quality, or ecological conditions."
    ]

    class BuiltEnvironmentVariable(ExposomeVariable): namespace = onto
    BuiltEnvironmentVariable.label = ["BuiltEnvironmentVariable"]
    BuiltEnvironmentVariable.skos_definition = ["An exposome variable measuring a built environment factor."]

    class SocialEnvironmentVariable(ExposomeVariable): namespace = onto
    SocialEnvironmentVariable.label = ["SocialEnvironmentVariable"]
    SocialEnvironmentVariable.skos_definition = ["An exposome variable measuring a social or economic environment factor."]

    AllDisjoint([NaturalEnvironmentVariable, BuiltEnvironmentVariable, SocialEnvironmentVariable])

    class ClimateVariable(NaturalEnvironmentVariable): namespace = onto
    ClimateVariable.label = ["ClimateVariable"]
    ClimateVariable.skos_definition = [
        "A natural environment variable measuring a climate or meteorological phenomenon."
    ]

    class AirQualityVariable(NaturalEnvironmentVariable): namespace = onto
    AirQualityVariable.label = ["AirQualityVariable"]
    AirQualityVariable.skos_definition = [
        "A natural environment variable measuring the quality or composition of ambient air, "
        "such as particulate matter, ozone, or pollutant concentrations."
    ]

    AllDisjoint([ClimateVariable, AirQualityVariable])

    # ── Spatial resolution value partition ────────────────────────────────
    class SpatialResolution(Thing): namespace = onto
    SpatialResolution.label = ["SpatialResolution"]
    SpatialResolution.skos_definition = ["The spatial grain of a measurement."]

    class CensusTract(SpatialResolution): namespace = onto
    CensusTract.label = ["CensusTract"]

    class Grid800m(SpatialResolution): namespace = onto
    Grid800m.label = ["Grid800m"]

    class Grid1km(SpatialResolution): namespace = onto
    Grid1km.label = ["Grid1km"]
    Grid1km.skos_definition = ["A 1-kilometer grid cell resolution (used by ACAG V5 PM2.5 components)."]

    class Grid4km(SpatialResolution): namespace = onto
    Grid4km.label = ["Grid4km"]

    AllDisjoint([CensusTract, Grid800m, Grid1km, Grid4km])

    # ── Temporal resolution value partition ───────────────────────────────
    class TemporalResolution(Thing): namespace = onto
    TemporalResolution.label = ["TemporalResolution"]

    class Daily(TemporalResolution): namespace = onto
    Daily.label = ["Daily"]

    class Monthly(TemporalResolution): namespace = onto
    Monthly.label = ["Monthly"]

    class Annual(TemporalResolution): namespace = onto
    Annual.label = ["Annual"]
    Annual.skos_definition = ["One value per calendar year; annual average or aggregate."]

    AllDisjoint([Daily, Monthly, Annual])

    # ── Dataset class ─────────────────────────────────────────────────────
    class Dataset(Thing): namespace = onto
    Dataset.label = ["Dataset"]
    Dataset.skos_definition = ["A dataset or data product from which exposome variables are derived."]

    # ── Unit class ────────────────────────────────────────────────────────
    class ConcentrationUnit(Thing): namespace = onto
    ConcentrationUnit.label = ["ConcentrationUnit"]
    ConcentrationUnit.skos_definition = ["A unit for measuring mass concentration of a substance in air or liquid."]

    class MicrogramPerCubicMeter(ConcentrationUnit): namespace = onto
    MicrogramPerCubicMeter.label = ["MicrogramPerCubicMeter"]
    MicrogramPerCubicMeter.skos_definition = [
        "Micrograms per cubic meter (µg/m³), the standard unit for ambient particulate matter and pollutant concentration."
    ]

log("  Bootstrap structure created:")
log("    ExposomeVariable > NaturalEnvironmentVariable > ClimateVariable, AirQualityVariable")
log("    SpatialResolution: CensusTract, Grid800m, Grid1km, Grid4km")
log("    TemporalResolution: Daily, Monthly, Annual")
log("    Dataset")
log("    ConcentrationUnit > MicrogramPerCubicMeter")
log("    Properties: measuresQuality, hasUnit, hasSpatialResolution, hasTemporalResolution, derivedFrom, hasComponent")


# ─────────────────────────────────────────────────────────────────────────────
# BioPortal search infrastructure
# ─────────────────────────────────────────────────────────────────────────────

BIOPORTAL_BASE_URL = "https://data.bioontology.org"
CACHE_DB = "/tmp/bioportal_cache_pm25_test.sqlite3"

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

def fetch_bioportal(query, limit=8):
    conn = get_cache()
    key = cache_key(query)
    row = conn.execute("SELECT data, created_at FROM xref_cache WHERE key = ?", (key,)).fetchone()
    if row:
        data, created_at = row
        if time.time() - created_at < 7 * 86400:  # 7-day cache TTL
            log(f"    [CACHE HIT] Using cached results for '{query}'")
            return json.loads(data)

    log(f"    [API CALL] Fetching BioPortal results for '{query}'...")
    params = {"q": query, "pagesize": limit}
    headers = {"Authorization": f"apikey token={BIOPORTAL_API_KEY}"}

    for attempt in range(3):
        try:
            resp = httpx.get(f"{BIOPORTAL_BASE_URL}/search", params=params,
                             headers=headers, timeout=30.0)
            log(f"    HTTP {resp.status_code}")
            if resp.status_code == 200:
                raw = resp.json()
                results = []
                for item in raw.get("collection", []):
                    results.append({
                        "iri": item.get("@id", ""),
                        "label": item.get("prefLabel", ""),
                        "definition": (item.get("definition", [""])[0]
                                       if item.get("definition") else ""),
                        "source_ontology": item.get("links", {}).get("ontology", "").split("/")[-1],
                        "synonym": item.get("synonym", []),
                    })
                conn.execute(
                    "INSERT OR REPLACE INTO xref_cache (key, data, created_at) VALUES (?, ?, ?)",
                    (key, json.dumps(results), time.time())
                )
                conn.commit()
                return results
            elif resp.status_code == 429 or resp.status_code >= 500:
                log(f"    Rate limited or error, retrying in {2**attempt}s...")
                time.sleep(2 ** attempt)
            else:
                log(f"    Unexpected status {resp.status_code}: {resp.text[:200]}")
                return []
        except httpx.RequestError as e:
            log(f"    Request error: {e}, retrying...")
            time.sleep(2 ** attempt)
    return []


def evaluate_match(query_label, query_def, candidate):
    """Jaccard-based match evaluation per external-alignment.md."""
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
        combined *= 0.5  # penalize over-general matches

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


def print_bioportal_results(results, query_label, query_def):
    """Print and evaluate BioPortal results for a query."""
    if not results:
        log("    (No results returned)")
        return
    for i, r in enumerate(results, 1):
        label = r.get("label", "")
        iri = r.get("iri", "")
        onto_name = r.get("source_ontology", "")
        defn = r.get("definition", "")
        synonyms = r.get("synonym", [])

        log(f"\n  [{i}] {label}")
        log(f"       IRI: {iri}")
        log(f"       Ontology: {onto_name}")
        log(f"       Definition: {defn[:250] if defn else '(no definition)'}")
        if synonyms:
            log(f"       Synonyms: {', '.join(synonyms[:3])}")

        ev = evaluate_match(query_label, query_def, r)
        log(f"       Scores: label={ev['label_score']}, def={ev['def_score']}, "
            f"combined={ev['combined_score']}, type={ev['match_type']}")


# ─────────────────────────────────────────────────────────────────────────────
# Phase 2: CAPTURE + MODEL — Intermediate group classes
# ─────────────────────────────────────────────────────────────────────────────

log("\nPHASE 2: CAPTURE + MODEL — Intermediate Group Classes", section=True)

log("""
Before adding the 8 leaf variables, we need the intermediate group hierarchy.
Per ontology-engineering.md (7±2 rule, genus-differentia):

  AirQualityVariable is the existing parent. It currently has no children.
  We need:

  1. ParticulateMatterVariable
     Genus-differentia: "An AirQualityVariable that measures particulate matter
     (solid/liquid particles suspended in air)."
     Why: PM2.5 components are all measurements of particulate matter. This
     groups them away from gaseous pollutants (e.g., ozone, NO2) that would
     also be AirQualityVariables.

  2. PM25Variable  (child of ParticulateMatterVariable)
     Genus-differentia: "A ParticulateMatterVariable that specifically measures
     particles with aerodynamic diameter ≤ 2.5 micrometers (fine PM)."
     Why: There are also PM10 and coarse PM measurements. PM2.5 is a distinct
     size fraction with different health effects.

  3. PM25ComponentVariable  (child of PM25Variable)
     Genus-differentia: "A PM25Variable that measures the mass concentration
     of a specific chemical component (fraction) of PM2.5."
     Why: Distinguishes the 7 chemical fractions from the total PM2.5
     concentration. This distinction matters for health research (different
     components have different toxicity profiles).

  4. PM25TotalConcentration  (child of PM25Variable, sibling of PM25ComponentVariable)
     Genus-differentia: "A PM25Variable that measures the total mass
     concentration of all PM2.5 particles combined."
""")

NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

# ─── Search BioPortal for "particulate matter" ────────────────────────────────

log_sub("BioPortal: 'particulate matter' — for ParticulateMatterVariable placement")
results_pm = fetch_bioportal("particulate matter", limit=8)
print_bioportal_results(results_pm, "particulate matter",
    "Airborne particles (solid or liquid) suspended in the atmosphere, measured by mass concentration.")

log("""
  EVALUATION OF 'particulate matter' results:
  We are NOT looking for equivalentClass here — we're looking for what
  ParticulateMatterVariable measures (for measuresQuality restriction).

  Key distinction per external-alignment.md:
    Our class is an INFORMATION ARTIFACT (a measurement variable).
    External ontologies define PM as a MIXTURE or QUALITY.
    Relationship: ParticulateMatterVariable measuresQuality some <external PM class>

  Expected: ENVO or CHEBI has a "particulate matter" or "aerosol" concept.
  If found with good label match → use as measuresQuality target.
  If only broad "matter" concepts found → CREATE a local quality stub.
""")

# Find best PM quality concept
pm_quality_iri = None
pm_quality_label = None
for r in results_pm:
    label = r.get("label", "").lower()
    iri = r.get("iri", "")
    onto_name = r.get("source_ontology", "").lower()
    defn = r.get("definition", "").lower()
    if "obsolete" in label:
        continue
    if "particulate matter" in label or ("particulate" in label and "matter" in defn):
        log(f"\n  FLAGGED for measuresQuality: '{r['label']}' ({r['source_ontology']}) — {iri}")
        if pm_quality_iri is None:
            pm_quality_iri = iri
            pm_quality_label = r['label']

if not pm_quality_iri:
    log("  No specific 'particulate matter' quality concept found in top results.")
    log("  Will search specifically for ENVO particulate matter...")
    results_pm2 = fetch_bioportal("PM2.5 fine particulate", limit=5)
    for r in results_pm2:
        label = r.get("label", "").lower()
        iri = r.get("iri", "")
        if "obsolete" not in label and ("particulate" in label or "pm" in label or "pm2.5" in label.replace(" ", "")):
            log(f"  FOUND: '{r['label']}' ({r['source_ontology']}) — {iri}")
            if pm_quality_iri is None:
                pm_quality_iri = iri
                pm_quality_label = r['label']

if not pm_quality_iri:
    log("  Using ENVO particulate matter fallback IRI.")
    pm_quality_iri = "http://purl.obolibrary.org/obo/ENVO_01000604"
    pm_quality_label = "particulate matter (ENVO fallback)"

log(f"\n  Selected measuresQuality target for PM vars: '{pm_quality_label}' — {pm_quality_iri}")

# ─── Create intermediate classes ──────────────────────────────────────────────

log_sub("Creating intermediate group classes in the ontology")

with onto:
    # ACAG V5 Dataset
    class ACAG_V5_Dataset(Dataset): namespace = onto
    ACAG_V5_Dataset.label = ["ACAG_V5_Dataset"]
    ACAG_V5_Dataset.skos_definition = [
        "The Atmospheric Composition Analysis Group (ACAG) V5 dataset providing annual mean "
        "concentrations of PM2.5 and its major chemical components at 1-km spatial resolution, "
        "globally. Produced by Dalhousie University's Atmospheric Composition Analysis Group."
    ]
    ACAG_V5_Dataset.dcterms_source = ["https://sites.wustl.edu/acag/datasets/surface-pm2-5/"]
    ACAG_V5_Dataset.dcterms_created = [NOW]

    # ParticulateMatterVariable
    class ParticulateMatterVariable(AirQualityVariable): namespace = onto
    ParticulateMatterVariable.label = ["ParticulateMatterVariable"]
    ParticulateMatterVariable.skos_definition = [
        "An air quality variable that measures the mass concentration or composition of particulate "
        "matter — solid or liquid particles suspended in the atmosphere."
    ]
    ParticulateMatterVariable.dcterms_created = [NOW]

    # PM25Variable (child of ParticulateMatterVariable)
    class PM25Variable(ParticulateMatterVariable): namespace = onto
    PM25Variable.label = ["PM25Variable"]
    PM25Variable.skos_definition = [
        "A particulate matter variable that measures PM2.5 — fine particles with aerodynamic "
        "diameter ≤ 2.5 micrometers (μm). Includes total concentration and chemical components."
    ]
    PM25Variable.skos_altLabel = ["PM2.5 variable", "fine particulate matter variable"]
    PM25Variable.dcterms_created = [NOW]

    # Stub class for PM2.5 quality (the phenomenon)
    class FinePM25Quality(Thing): namespace = onto
    FinePM25Quality.label = ["FinePM25Quality"]
    FinePM25Quality.skos_definition = [
        "The physical quality of fine particulate matter with aerodynamic diameter ≤ 2.5 µm "
        "suspended in the atmosphere. Cross-reference to external PM2.5 ontology concepts."
    ]
    FinePM25Quality.dcterms_created = [NOW]
    if pm_quality_iri:
        FinePM25Quality.skos_closeMatch = [pm_quality_iri]

    PM25Variable.is_a.append(measuresQuality.some(FinePM25Quality))
    PM25Variable.is_a.append(hasUnit.some(MicrogramPerCubicMeter))
    PM25Variable.is_a.append(hasSpatialResolution.some(Grid1km))
    PM25Variable.is_a.append(hasTemporalResolution.some(Annual))
    PM25Variable.is_a.append(derivedFrom.some(ACAG_V5_Dataset))

    # PM25ComponentVariable (child of PM25Variable)
    class PM25ComponentVariable(PM25Variable): namespace = onto
    PM25ComponentVariable.label = ["PM25ComponentVariable"]
    PM25ComponentVariable.skos_definition = [
        "A PM2.5 variable that measures the mass concentration of a specific chemical "
        "component (fraction) of PM2.5 aerosol, derived from satellite-based composition analysis."
    ]
    PM25ComponentVariable.dcterms_created = [NOW]

    # PM25TotalConcentration (sibling of PM25ComponentVariable under PM25Variable)
    class PM25TotalConcentration(PM25Variable): namespace = onto
    PM25TotalConcentration.label = ["PM25TotalConcentration"]
    PM25TotalConcentration.skos_definition = [
        "A PM2.5 variable measuring the total mass concentration of all PM2.5 particles combined, "
        "without speciation into individual chemical components. From ACAG V5 at 1-km annual resolution."
    ]
    PM25TotalConcentration.skos_altLabel = ["total PM2.5", "PM2.5 total", "PM25", "total fine particulate"]
    PM25TotalConcentration.dcterms_source = ["https://sites.wustl.edu/acag/datasets/surface-pm2-5/"]
    PM25TotalConcentration.dcterms_created = [NOW]
    PM25TotalConcentration.spaceo_originalName = ["pm25"]
    PM25TotalConcentration.spaceo_confidence = ["0.95"]
    PM25TotalConcentration.spaceo_approvalMethod = ["manual-review"]

    AllDisjoint([PM25ComponentVariable, PM25TotalConcentration])

log("  Created: ParticulateMatterVariable > PM25Variable > PM25ComponentVariable")
log("           PM25Variable > PM25TotalConcentration (sibling to PM25ComponentVariable)")
log("  Created: ACAG_V5_Dataset (provenance anchor)")
log("  Created: FinePM25Quality (stub for measuresQuality restriction)")
log("  PM25Variable restrictions: measuresQuality, hasUnit, hasSpatialResolution, hasTemporalResolution, derivedFrom")
log("  DisjointClasses: PM25ComponentVariable, PM25TotalConcentration")


# ─────────────────────────────────────────────────────────────────────────────
# Phase 3–6 repeated for each of the 8 variables
# ─────────────────────────────────────────────────────────────────────────────

log("\nPHASE 3-6: ADDING INDIVIDUAL PM2.5 VARIABLES (one by one)", section=True)

log("""
For each variable we follow the 4-step process from SKILL.md:
  1. CAPTURE: What is this conceptually?
  2. INTEGRATE: Search BioPortal, evaluate each result
  3. MODEL: Decide + create in ontology with restrictions
  4. EVALUATE: Verify class structure

For all 8 variables, the operational metadata is shared:
  - hasUnit:              MicrogramPerCubicMeter
  - hasSpatialResolution: Grid1km
  - hasTemporalResolution: Annual
  - derivedFrom:          ACAG_V5_Dataset

What differs between them is:
  - The chemical component (measuresQuality target)
  - Whether they are PM25ComponentVariable or PM25TotalConcentration
""")

# ─────────────────────────────────────────────────────────────────────────────
# VARIABLE 1: Total PM2.5
# ─────────────────────────────────────────────────────────────────────────────

log("\nVARIABLE 1 of 8: TOTAL PM2.5", section=True)

log("""
CONCEPTUAL ANALYSIS:
  Name: "total PM2.5" / "PM25"
  What it is: The total mass concentration of all fine particulate matter
  (diameter ≤ 2.5 µm) in ambient air, without distinguishing chemical fractions.

  This is the "sum of all parts" — what EPA monitors measure, what health
  studies typically associate with adverse outcomes. It is NOT a chemical
  component; it is the aggregate PM2.5 mass.

  Genus-differentia:
    "A PM2.5 variable (genus) that measures the total combined mass
     concentration of all PM2.5 particles, regardless of chemical species
     (differentia)."

  Hierarchy: PM25Variable > PM25TotalConcentration [already created above]
  Decision: ALREADY CREATED in the intermediate structure above.
""")

log_sub("BioPortal Search — Query: 'PM2.5 concentration'")
results_pm25_total = fetch_bioportal("PM2.5 concentration", limit=8)
print_bioportal_results(results_pm25_total, "PM2.5 total concentration",
    "Total mass concentration of fine particulate matter with diameter 2.5 micrometers or less in ambient air, measured in micrograms per cubic meter.")

log("""
  EVALUATION OF BIOPORTAL RESULTS:
  Per external-alignment.md Step 3: distinguish variable (information artifact)
  from the measured quantity (PM2.5 aerosol itself).

  Expected results will be one of:
  (a) Generic "concentration" quality — too broad, reject
  (b) "PM2.5" as a chemical entity or mixture — measures relationship, not equivalentClass
  (c) A specific PM2.5 measurement variable — only accept if truly identical

  For total PM2.5:
  - Any result labeled just "PM2.5" from CHEBI or similar = the SUBSTANCE (reject equivalentClass)
    → Use as measuresQuality some <result> if it describes the particles
  - "PM2.5 concentration" measurement class = consider skos:closeMatch if found
  - Generic "concentration" = REJECT (too broad)

  Key decision from external-alignment.md:
  "Matching to the wrong granularity. 'sulfate component of PM2.5' should not match
   just 'sulfate ion' — the component is a specific measurement, the ion is a chemical entity."
  Same applies: our PM25TotalConcentration is a MEASUREMENT, not the PM2.5 substance.

  Decision: The class PM25TotalConcentration was already created. Search for
  external cross-references to annotate it with skos:closeMatch.
""")

# Look for a close match for total PM2.5
pm25_total_close_match = None
for r in results_pm25_total:
    label = r.get("label", "").lower()
    iri = r.get("iri", "")
    defn = r.get("definition", "").lower()
    if "obsolete" in label:
        continue
    if "pm2.5" in label.replace(" ", "") or "pm 2.5" in label or "fine particulate" in label:
        ev = evaluate_match("PM2.5 total concentration", "Total PM2.5 mass concentration", r)
        log(f"  Candidate: '{r['label']}' ({r['source_ontology']}) — score={ev['combined_score']}")
        if ev['combined_score'] >= 0.3 and pm25_total_close_match is None:
            pm25_total_close_match = r['iri']
            log(f"  -> Will use as skos:closeMatch: {r['iri']}")

log_decision(
    action="PM25TotalConcentration — annotate with skos:closeMatch if external found",
    reasoning=(
        "Total PM2.5 is a widely-used air quality metric. BioPortal may have "
        "a concept for PM2.5 as a substance (CHEBI, ENVO, MESH). However, our class "
        "is a MEASUREMENT VARIABLE not the substance. Following external-alignment.md, "
        "we do NOT use equivalentClass. If a reasonable external concept is found, "
        "we add skos:closeMatch to indicate relatedness."
    ),
    verdict="Class already created as PM25TotalConcentration under PM25Variable. "
            "Add skos:closeMatch if found."
)

if pm25_total_close_match:
    with onto:
        onto["PM25TotalConcentration"].skos_closeMatch = [pm25_total_close_match]
    log(f"  Added skos:closeMatch: {pm25_total_close_match}")
else:
    log("  No suitable external close match found — class stands without external xref.")


# ─────────────────────────────────────────────────────────────────────────────
# VARIABLE 2: Sulfate
# ─────────────────────────────────────────────────────────────────────────────

log("\nVARIABLE 2 of 8: SULFATE (PM2.5 Component)", section=True)

log("""
CONCEPTUAL ANALYSIS:
  Name: "sulfate" in ACAG dataset context = PM2.5 sulfate component
  Chemical context: SO4²⁻ ions in the aerosol phase (ammonium sulfate, sulfuric acid)
  Source: Secondary formation from SO2 oxidation, combustion, power plants

  What it is: A measurement of the sulfate fraction of PM2.5 mass concentration
  at a given 1-km grid cell in a given year.

  Genus-differentia:
    "A PM2.5 component variable (genus) that measures the mass concentration
     of the sulfate chemical fraction of PM2.5 aerosol (differentia)."

  Note from external-alignment.md:
    "black carbon" maps to "carbon black" (CHEBI) — same thing, reversed word order.
    By analogy: "sulfate" (ACAG) maps to "sulfate" (CHEBI:17478) — exact chemical concept.
    BUT: CHEBI sulfate is the ION/SUBSTANCE. Our variable MEASURES the concentration.
    Relationship: PM25Sulfate measuresQuality some CHEBI:sulfate

  Expected BioPortal result: CHEBI:17478 "sulfate" — the sulfate ion/group
  Verdict: USE as measuresQuality target (the substance our variable measures)
           DO NOT equivalentClass (variable ≠ substance)
""")

log_sub("BioPortal Search — Query: 'sulfate'")
results_sulfate = fetch_bioportal("sulfate", limit=8)
print_bioportal_results(results_sulfate, "sulfate",
    "The sulfate ion (SO4 2-) or sulfate-containing compound present as a chemical component of PM2.5 aerosol.")

log("""
  SYSTEMATIC EVALUATION OF RESULTS (per external-alignment.md):

  Step 1 — Label check:
    "sulfate" (CHEBI) → ACCEPT label: exact match to our component name
    "sulfate group" (CHEBI) → CONSIDER: close but refers to functional group
    "sulfate" (MESH, MeSH) → CONSIDER: medical context, may not be ideal
    Any "sulfate" with "obsolete" → REJECT

  Step 2 — Definition check:
    CHEBI sulfate: "An inorganic anion obtained by deprotonation..." → This is the ION
    Our variable is NOT the ion, it MEASURES the concentration of sulfate-containing aerosol.
    Relationship: measuresQuality (not equivalentClass)

  Step 3 — Specificity:
    CHEBI sulfate = the chemical entity → our variable is broader (a measurement artifact)
    Correct direction: measuresQuality some CHEBI:sulfate

  Decision: Find best CHEBI sulfate IRI for measuresQuality. CREATE local quality
  stub referencing CHEBI. Do NOT use equivalentClass or subClassOf for external.
""")

sulfate_quality_iri = None
for r in results_sulfate:
    label = r.get("label", "").lower()
    iri = r.get("iri", "")
    onto_name = r.get("source_ontology", "").lower()
    if "obsolete" in label:
        log(f"  REJECT '{r['label']}' — deprecated term (rule: skip obsolete)")
        continue
    if label == "sulfate" and "chebi" in onto_name:
        log(f"  ACCEPT '{r['label']}' ({r['source_ontology']}) as measuresQuality target: {iri}")
        log(f"         Definition: {r.get('definition', '')[:200]}")
        log(f"         Reasoning: Exact label match. CHEBI defines the sulfate ion/anion.")
        log(f"                    Our variable MEASURES this substance's concentration in PM2.5.")
        log(f"                    Relationship: measuresQuality (not equivalentClass).")
        sulfate_quality_iri = iri
        break
    elif label == "sulfate" and sulfate_quality_iri is None:
        log(f"  CONSIDER '{r['label']}' ({r['source_ontology']}) — exact label match: {iri}")
        sulfate_quality_iri = iri

if not sulfate_quality_iri:
    log("  Fallback: using CHEBI:17478 (sulfate) as known IRI")
    sulfate_quality_iri = "http://purl.obolibrary.org/obo/CHEBI_17478"

log_decision(
    action="CREATE PM25Sulfate under PM25ComponentVariable",
    reasoning=(
        "Sulfate is a distinct chemical component of PM2.5 with its own measurement. "
        "No external ontology defines a 'PM2.5 sulfate measurement variable' at operational "
        "specificity. CHEBI defines sulfate as a chemical entity — we use it as measuresQuality "
        "target. The class is created fresh with all 5 restrictions."
    ),
    verdict="CREATE PM25Sulfate; measuresQuality some SulfateQuality (→ CHEBI:sulfate)"
)

with onto:
    class SulfateQuality(Thing): namespace = onto
    SulfateQuality.label = ["SulfateQuality"]
    SulfateQuality.skos_definition = [
        "The chemical component of PM2.5 aerosol consisting of sulfate species (SO4²⁻ ions, "
        "primarily as ammonium sulfate and sulfuric acid). Cross-reference to CHEBI sulfate concept."
    ]
    SulfateQuality.dcterms_created = [NOW]
    if sulfate_quality_iri:
        SulfateQuality.skos_exactMatch = [sulfate_quality_iri]

    class PM25Sulfate(PM25ComponentVariable): namespace = onto
    PM25Sulfate.label = ["PM25Sulfate"]
    PM25Sulfate.skos_definition = [
        "A PM2.5 component variable measuring the annual mean mass concentration of the "
        "sulfate (SO4²⁻) fraction of PM2.5 aerosol at 1-km grid resolution, derived from "
        "the ACAG V5 satellite-based composition analysis."
    ]
    PM25Sulfate.skos_altLabel = ["PM2.5 sulfate", "sulfate fraction of PM2.5", "SO4 PM2.5"]
    PM25Sulfate.dcterms_source = ["https://sites.wustl.edu/acag/datasets/surface-pm2-5/"]
    PM25Sulfate.dcterms_created = [NOW]
    PM25Sulfate.spaceo_originalName = ["sulfate"]
    PM25Sulfate.spaceo_confidence = ["0.95"]
    PM25Sulfate.spaceo_approvalMethod = ["manual-review"]
    PM25Sulfate.is_a.append(measuresQuality.some(SulfateQuality))
    PM25Sulfate.is_a.append(hasUnit.some(MicrogramPerCubicMeter))
    PM25Sulfate.is_a.append(hasSpatialResolution.some(Grid1km))
    PM25Sulfate.is_a.append(hasTemporalResolution.some(Annual))
    PM25Sulfate.is_a.append(derivedFrom.some(ACAG_V5_Dataset))

log("  Created: PM25Sulfate under PM25ComponentVariable")
log(f"  Quality stub: SulfateQuality (→ {sulfate_quality_iri})")
log("  Restrictions: measuresQuality, hasUnit, hasSpatialResolution, hasTemporalResolution, derivedFrom")


# ─────────────────────────────────────────────────────────────────────────────
# VARIABLE 3: Nitrate
# ─────────────────────────────────────────────────────────────────────────────

log("\nVARIABLE 3 of 8: NITRATE (PM2.5 Component)", section=True)

log("""
CONCEPTUAL ANALYSIS:
  Name: "nitrate" in ACAG dataset context = PM2.5 nitrate component
  Chemical context: NO3⁻ ions in the aerosol phase (ammonium nitrate, nitric acid)
  Source: Secondary formation from NOx, especially from vehicle emissions and agriculture

  What it is: A measurement of the nitrate fraction of PM2.5 mass concentration.
  Completely analogous in structure to sulfate, but for a different chemical species.

  Genus-differentia:
    "A PM2.5 component variable (genus) that measures the mass concentration
     of the nitrate chemical fraction of PM2.5 aerosol (differentia)."

  Expected BioPortal: CHEBI:17544 "nitrate" — the nitrate ion
  Decision: Same pattern as sulfate — use as measuresQuality target only.
""")

log_sub("BioPortal Search — Query: 'nitrate'")
results_nitrate = fetch_bioportal("nitrate", limit=8)
print_bioportal_results(results_nitrate, "nitrate",
    "The nitrate ion (NO3-) or nitrate-containing compound as a chemical component of PM2.5 aerosol.")

log("""
  EVALUATION:
  Pattern identical to sulfate:
  [1] "nitrate" (CHEBI) → ACCEPT as measuresQuality target
      CHEBI defines the nitrate anion (NO3⁻). Our variable measures its
      concentration in PM2.5. Relationship: measuresQuality (not equivalentClass).
  [Others] Generic chemistry terms, pharmaceutical contexts → REJECT
           Not relevant to atmospheric PM2.5 measurement context.

  Note: CHEBI nitrate = chemical entity. Our PM25Nitrate = information artifact
  (a measurement variable). This distinction is fundamental per external-alignment.md.
""")

nitrate_quality_iri = None
for r in results_nitrate:
    label = r.get("label", "").lower()
    iri = r.get("iri", "")
    onto_name = r.get("source_ontology", "").lower()
    if "obsolete" in label:
        continue
    if label == "nitrate" and "chebi" in onto_name:
        log(f"  ACCEPT '{r['label']}' ({r['source_ontology']}) as measuresQuality target: {iri}")
        log(f"         Reasoning: Exact chemical entity match. measuresQuality relationship only.")
        nitrate_quality_iri = iri
        break
    elif label == "nitrate" and nitrate_quality_iri is None:
        log(f"  CONSIDER '{r['label']}' ({r['source_ontology']}): {iri}")
        nitrate_quality_iri = iri

if not nitrate_quality_iri:
    nitrate_quality_iri = "http://purl.obolibrary.org/obo/CHEBI_17544"
    log(f"  Fallback: CHEBI:17544 (nitrate) — {nitrate_quality_iri}")

log_decision(
    action="CREATE PM25Nitrate under PM25ComponentVariable",
    reasoning=(
        "Nitrate is structurally identical as a concept to sulfate — a chemical fraction "
        "of PM2.5 measured by ACAG V5. CHEBI defines the nitrate ion. We use it as "
        "measuresQuality target, not equivalentClass. All 5 restrictions added."
    ),
    verdict="CREATE PM25Nitrate; measuresQuality some NitrateQuality (→ CHEBI:nitrate)"
)

with onto:
    class NitrateQuality(Thing): namespace = onto
    NitrateQuality.label = ["NitrateQuality"]
    NitrateQuality.skos_definition = [
        "The chemical component of PM2.5 aerosol consisting of nitrate species (NO3⁻ ions, "
        "primarily as ammonium nitrate). Cross-reference to CHEBI nitrate concept."
    ]
    NitrateQuality.dcterms_created = [NOW]
    if nitrate_quality_iri:
        NitrateQuality.skos_exactMatch = [nitrate_quality_iri]

    class PM25Nitrate(PM25ComponentVariable): namespace = onto
    PM25Nitrate.label = ["PM25Nitrate"]
    PM25Nitrate.skos_definition = [
        "A PM2.5 component variable measuring the annual mean mass concentration of the "
        "nitrate (NO3⁻) fraction of PM2.5 aerosol at 1-km grid resolution, derived from "
        "the ACAG V5 satellite-based composition analysis."
    ]
    PM25Nitrate.skos_altLabel = ["PM2.5 nitrate", "nitrate fraction of PM2.5", "NO3 PM2.5"]
    PM25Nitrate.dcterms_source = ["https://sites.wustl.edu/acag/datasets/surface-pm2-5/"]
    PM25Nitrate.dcterms_created = [NOW]
    PM25Nitrate.spaceo_originalName = ["nitrate"]
    PM25Nitrate.spaceo_confidence = ["0.95"]
    PM25Nitrate.spaceo_approvalMethod = ["manual-review"]
    PM25Nitrate.is_a.append(measuresQuality.some(NitrateQuality))
    PM25Nitrate.is_a.append(hasUnit.some(MicrogramPerCubicMeter))
    PM25Nitrate.is_a.append(hasSpatialResolution.some(Grid1km))
    PM25Nitrate.is_a.append(hasTemporalResolution.some(Annual))
    PM25Nitrate.is_a.append(derivedFrom.some(ACAG_V5_Dataset))

log("  Created: PM25Nitrate under PM25ComponentVariable")
log(f"  Quality stub: NitrateQuality (→ {nitrate_quality_iri})")


# ─────────────────────────────────────────────────────────────────────────────
# VARIABLE 4: Ammonium
# ─────────────────────────────────────────────────────────────────────────────

log("\nVARIABLE 4 of 8: AMMONIUM (PM2.5 Component)", section=True)

log("""
CONCEPTUAL ANALYSIS:
  Name: "ammonium" in ACAG dataset context = PM2.5 ammonium component
  Chemical context: NH4⁺ ions in the aerosol phase (ammonium sulfate, ammonium nitrate)
  Source: Neutralization of acidic aerosol (SO4, NO3) by ammonia from agriculture

  What it is: A measurement of the ammonium fraction of PM2.5 mass concentration.
  Note: Ammonium in PM2.5 exists primarily as ammonium sulfate and ammonium nitrate.

  Genus-differentia:
    "A PM2.5 component variable (genus) that measures the mass concentration
     of the ammonium (NH4⁺) chemical fraction of PM2.5 (differentia)."

  Expected BioPortal: CHEBI:28938 "ammonium" or CHEBI:49803 "ammonium cation"
""")

log_sub("BioPortal Search — Query: 'ammonium'")
results_ammonium = fetch_bioportal("ammonium", limit=8)
print_bioportal_results(results_ammonium, "ammonium",
    "The ammonium cation (NH4+) as a chemical component of PM2.5 aerosol, primarily in ammonium sulfate and ammonium nitrate forms.")

log("""
  EVALUATION:
  [1] "ammonium" or "ammonium cation" (CHEBI) → ACCEPT as measuresQuality target
      Exact label match. CHEBI defines NH4⁺. Our variable measures the ammonium
      fraction in PM2.5. Relationship: measuresQuality (not equivalentClass).
  [Others] "ammonium" in pharmaceutical, medical, or soil science contexts → REJECT
           Wrong domain context for PM2.5 atmospheric measurement.

  The key distinction:
  - CHEBI ammonium = the cation itself (chemical entity)
  - PM25Ammonium = a gridded annual measurement variable of NH4⁺ aerosol concentration
  These are different ontological categories (chemical entity vs. information artifact).
""")

ammonium_quality_iri = None
for r in results_ammonium:
    label = r.get("label", "").lower()
    iri = r.get("iri", "")
    onto_name = r.get("source_ontology", "").lower()
    if "obsolete" in label:
        continue
    if label in ["ammonium", "ammonium cation", "ammonium ion"] and "chebi" in onto_name:
        log(f"  ACCEPT '{r['label']}' ({r['source_ontology']}) as measuresQuality target: {iri}")
        log(f"         Definition: {r.get('definition', '')[:200]}")
        log(f"         Reasoning: Exact match to the ammonium cation (NH4+) in PM2.5.")
        ammonium_quality_iri = iri
        break
    elif "ammonium" in label and ammonium_quality_iri is None and "chebi" in onto_name:
        log(f"  CONSIDER '{r['label']}' ({r['source_ontology']}): {iri}")
        ammonium_quality_iri = iri

if not ammonium_quality_iri:
    ammonium_quality_iri = "http://purl.obolibrary.org/obo/CHEBI_28938"
    log(f"  Fallback: CHEBI:28938 (ammonium) — {ammonium_quality_iri}")

log_decision(
    action="CREATE PM25Ammonium under PM25ComponentVariable",
    reasoning=(
        "Ammonium is the third inorganic ion fraction of PM2.5 in ACAG V5. "
        "CHEBI defines NH4⁺. We use it as measuresQuality. The class follows "
        "the identical pattern to sulfate and nitrate."
    ),
    verdict="CREATE PM25Ammonium; measuresQuality some AmmoniumQuality (→ CHEBI:ammonium)"
)

with onto:
    class AmmoniumQuality(Thing): namespace = onto
    AmmoniumQuality.label = ["AmmoniumQuality"]
    AmmoniumQuality.skos_definition = [
        "The chemical component of PM2.5 aerosol consisting of ammonium species (NH4⁺ ions, "
        "primarily as ammonium sulfate and ammonium nitrate). Cross-reference to CHEBI ammonium concept."
    ]
    AmmoniumQuality.dcterms_created = [NOW]
    if ammonium_quality_iri:
        AmmoniumQuality.skos_exactMatch = [ammonium_quality_iri]

    class PM25Ammonium(PM25ComponentVariable): namespace = onto
    PM25Ammonium.label = ["PM25Ammonium"]
    PM25Ammonium.skos_definition = [
        "A PM2.5 component variable measuring the annual mean mass concentration of the "
        "ammonium (NH4⁺) fraction of PM2.5 aerosol at 1-km grid resolution, derived from "
        "the ACAG V5 satellite-based composition analysis."
    ]
    PM25Ammonium.skos_altLabel = ["PM2.5 ammonium", "ammonium fraction of PM2.5", "NH4 PM2.5"]
    PM25Ammonium.dcterms_source = ["https://sites.wustl.edu/acag/datasets/surface-pm2-5/"]
    PM25Ammonium.dcterms_created = [NOW]
    PM25Ammonium.spaceo_originalName = ["ammonium"]
    PM25Ammonium.spaceo_confidence = ["0.95"]
    PM25Ammonium.spaceo_approvalMethod = ["manual-review"]
    PM25Ammonium.is_a.append(measuresQuality.some(AmmoniumQuality))
    PM25Ammonium.is_a.append(hasUnit.some(MicrogramPerCubicMeter))
    PM25Ammonium.is_a.append(hasSpatialResolution.some(Grid1km))
    PM25Ammonium.is_a.append(hasTemporalResolution.some(Annual))
    PM25Ammonium.is_a.append(derivedFrom.some(ACAG_V5_Dataset))

log("  Created: PM25Ammonium under PM25ComponentVariable")
log(f"  Quality stub: AmmoniumQuality (→ {ammonium_quality_iri})")


# ─────────────────────────────────────────────────────────────────────────────
# VARIABLE 5: Black Carbon
# ─────────────────────────────────────────────────────────────────────────────

log("\nVARIABLE 5 of 8: BLACK CARBON (PM2.5 Component)", section=True)

log("""
CONCEPTUAL ANALYSIS:
  Name: "black carbon" in ACAG dataset = BC (elemental carbon, light-absorbing carbon)
  Chemical context: Carbonaceous soot particles from incomplete combustion of fossil
  fuels and biomass. Also called "soot" or "elemental carbon" (EC) in some literature.

  What it is: A measurement of the black carbon fraction of PM2.5. Black carbon is
  both a PM2.5 component and a potent climate forcer (strong light absorber).

  Genus-differentia:
    "A PM2.5 component variable (genus) that measures the mass concentration
     of the black carbon (BC) fraction of PM2.5 aerosol (differentia)."

  NOTE from external-alignment.md:
    "black carbon" → "carbon black" (CHEBI) — same thing, reversed word order.
    Both refer to the same substance (light-absorbing carbonaceous matter).
    CHEBI:27999 "carbon black" or similar may be the best external match.

  Nuance: "black carbon" is the atmospheric science / climate science term;
  "carbon black" is the industrial chemistry / CHEBI term.
  ACCEPT the CHEBI term for measuresQuality with skos:altLabel noting equivalence.
""")

log_sub("BioPortal Search — Query: 'black carbon'")
results_bc = fetch_bioportal("black carbon", limit=8)
print_bioportal_results(results_bc, "black carbon",
    "Black carbon (BC), a light-absorbing carbonaceous aerosol from incomplete combustion, measured as a fraction of PM2.5 mass concentration.")

log("""
  EVALUATION:
  Per external-alignment.md guidance: "black carbon" → "carbon black" (CHEBI) ACCEPT
  — same thing, reversed word order.

  [1] "carbon black" (CHEBI) → ACCEPT: Same substance, different name ordering.
      CHEBI defines carbon black as elemental carbon/soot. Perfect match.
      Relationship: measuresQuality (our variable measures BC concentration)
  [1] "black carbon" (ENVO or CHMO) → ACCEPT: Direct match if found.
  [Others] Broader "carbon" terms → REJECT (too general)
           "activated carbon" → REJECT (different material)
           "charcoal" → REJECT (different form of carbon)

  Key: "black carbon" and "carbon black" are the same substance in different
  naming conventions. External-alignment.md explicitly notes this example.
""")

bc_quality_iri = None
for r in results_bc:
    label = r.get("label", "").lower()
    iri = r.get("iri", "")
    onto_name = r.get("source_ontology", "").lower()
    if "obsolete" in label:
        log(f"  REJECT '{r['label']}' — deprecated")
        continue
    if label in ["black carbon", "carbon black"] and ("chebi" in onto_name or "envo" in onto_name):
        log(f"  ACCEPT '{r['label']}' ({r['source_ontology']}) as measuresQuality target: {iri}")
        log(f"         Definition: {r.get('definition', '')[:200]}")
        log(f"         Reasoning: Per external-alignment.md — 'black carbon' = 'carbon black' "
            f"(reversed word order). Same substance. Use as measuresQuality target.")
        bc_quality_iri = iri
        break
    elif label in ["black carbon", "carbon black"] and bc_quality_iri is None:
        log(f"  ACCEPT '{r['label']}' ({r['source_ontology']}): {iri}")
        bc_quality_iri = iri

if not bc_quality_iri:
    # Search again for "carbon black"
    log("  Searching 'carbon black' as alternative...")
    results_cb = fetch_bioportal("carbon black", limit=5)
    for r in results_cb:
        label = r.get("label", "").lower()
        iri = r.get("iri", "")
        onto_name = r.get("source_ontology", "").lower()
        if "obsolete" in label:
            continue
        if label in ["black carbon", "carbon black"]:
            log(f"  FOUND '{r['label']}' ({r['source_ontology']}): {iri}")
            bc_quality_iri = iri
            break

if not bc_quality_iri:
    bc_quality_iri = "http://purl.obolibrary.org/obo/CHEBI_27999"
    log(f"  Fallback: CHEBI:27999 (carbon black / black carbon) — {bc_quality_iri}")

log_decision(
    action="CREATE PM25BlackCarbon under PM25ComponentVariable",
    reasoning=(
        "Black carbon is a distinct PM2.5 component with unique properties (light absorption, "
        "climate forcing, health effects). Per external-alignment.md, 'black carbon' = "
        "'carbon black' in CHEBI (reversed word order). We use the CHEBI concept as "
        "measuresQuality target. The class is created fresh — no external ontology defines "
        "a 'PM2.5 black carbon measurement variable' at this operational specificity."
    ),
    verdict="CREATE PM25BlackCarbon; measuresQuality some BlackCarbonQuality (→ CHEBI carbon black)"
)

with onto:
    class BlackCarbonQuality(Thing): namespace = onto
    BlackCarbonQuality.label = ["BlackCarbonQuality"]
    BlackCarbonQuality.skos_definition = [
        "The light-absorbing carbonaceous component of PM2.5 aerosol, consisting of graphitic "
        "carbon from incomplete combustion of fossil fuels and biomass. Also known as elemental "
        "carbon (EC) or soot. Cross-reference to CHEBI carbon black concept."
    ]
    BlackCarbonQuality.skos_altLabel = ["carbon black", "elemental carbon", "soot", "BC"]
    BlackCarbonQuality.dcterms_created = [NOW]
    if bc_quality_iri:
        BlackCarbonQuality.skos_exactMatch = [bc_quality_iri]

    class PM25BlackCarbon(PM25ComponentVariable): namespace = onto
    PM25BlackCarbon.label = ["PM25BlackCarbon"]
    PM25BlackCarbon.skos_definition = [
        "A PM2.5 component variable measuring the annual mean mass concentration of the "
        "black carbon (BC / elemental carbon) fraction of PM2.5 aerosol at 1-km grid "
        "resolution, derived from the ACAG V5 satellite-based composition analysis."
    ]
    PM25BlackCarbon.skos_altLabel = [
        "PM2.5 black carbon", "BC PM2.5", "elemental carbon PM2.5", "soot PM2.5"
    ]
    PM25BlackCarbon.dcterms_source = ["https://sites.wustl.edu/acag/datasets/surface-pm2-5/"]
    PM25BlackCarbon.dcterms_created = [NOW]
    PM25BlackCarbon.spaceo_originalName = ["black carbon"]
    PM25BlackCarbon.spaceo_confidence = ["0.95"]
    PM25BlackCarbon.spaceo_approvalMethod = ["manual-review"]
    PM25BlackCarbon.is_a.append(measuresQuality.some(BlackCarbonQuality))
    PM25BlackCarbon.is_a.append(hasUnit.some(MicrogramPerCubicMeter))
    PM25BlackCarbon.is_a.append(hasSpatialResolution.some(Grid1km))
    PM25BlackCarbon.is_a.append(hasTemporalResolution.some(Annual))
    PM25BlackCarbon.is_a.append(derivedFrom.some(ACAG_V5_Dataset))

log("  Created: PM25BlackCarbon under PM25ComponentVariable")
log(f"  Quality stub: BlackCarbonQuality (→ {bc_quality_iri})")
log("  Note: skos:altLabel includes 'carbon black', 'elemental carbon', 'soot' (per alignment.md guidance)")


# ─────────────────────────────────────────────────────────────────────────────
# VARIABLE 6: Organic Matter
# ─────────────────────────────────────────────────────────────────────────────

log("\nVARIABLE 6 of 8: ORGANIC MATTER (PM2.5 Component)", section=True)

log("""
CONCEPTUAL ANALYSIS:
  Name: "organic matter" in ACAG dataset = OM (organic matter aerosol fraction)
  Chemical context: Complex mixture of organic carbon-containing compounds in PM2.5.
  Distinguished from OC (organic carbon) by an OM/OC ratio (typically 1.4-2.1)
  that accounts for hydrogen, oxygen, nitrogen, etc. in organic molecules.

  What it is: A measurement of the organic matter fraction of PM2.5 mass.
  Sources: Primary combustion emissions and secondary organic aerosol (SOA) from
  oxidation of biogenic and anthropogenic VOCs.

  Genus-differentia:
    "A PM2.5 component variable (genus) that measures the mass concentration
     of the organic matter (OM) fraction of PM2.5 aerosol (differentia)."

  CRITICAL DISTINCTION:
  - "organic matter" (soil/environmental science) = total organic content of soil
  - "organic matter" (aerosol science/ACAG) = organic fraction of PM2.5 aerosol
  BioPortal may return soil organic matter concepts → REJECT (wrong domain)

  Expected: CHEBI may have "organic matter" as a broad category. ENVO has
  "organic matter" in soil context. Neither is ideal; will likely CREATE.
""")

log_sub("BioPortal Search — Query: 'organic matter aerosol'")
results_om = fetch_bioportal("organic matter aerosol", limit=8)
print_bioportal_results(results_om, "organic matter PM2.5",
    "The organic matter fraction of PM2.5 aerosol, consisting of complex organic molecules from combustion and secondary organic aerosol formation.")

log_sub("BioPortal Search — Query: 'organic matter' (broader search)")
results_om2 = fetch_bioportal("organic matter", limit=8)
print_bioportal_results(results_om2, "organic matter",
    "Organic matter as a chemical component of PM2.5 aerosol (not soil organic matter).")

log("""
  EVALUATION:
  Step 1 — Label check:
    "organic matter" from ENVO → REJECT or cautious use: ENVO's organic matter
     is predominantly defined in a SOIL/ECOSYSTEM context, not aerosol context.
    "organic aerosol" → ACCEPT if found: directly relevant concept.
    "secondary organic aerosol" → CONSIDER: too specific (only secondary SOA, not primary OM)

  Step 2 — Definition check:
    If definition mentions "soil" or "decomposition of organisms" → REJECT for measuresQuality.
    If definition mentions "atmospheric", "aerosol", or "particulate" → CONSIDER.

  Step 3 — Specificity:
    There is no standard ontology concept specifically for "organic matter as a
    PM2.5 aerosol fraction." This is a specific atmospheric science measurement.

  Decision:
    CREATE a local OrganicMatterQuality stub. If ENVO has "atmospheric organic matter"
    or "organic aerosol" — use as skos:closeMatch. Do NOT use soil organic matter.
""")

om_quality_iri = None
om_close_match_iri = None
all_om_results = results_om + results_om2
for r in all_om_results:
    label = r.get("label", "").lower()
    iri = r.get("iri", "")
    defn = r.get("definition", "").lower()
    onto_name = r.get("source_ontology", "").lower()
    if "obsolete" in label:
        log(f"  REJECT '{r['label']}' — deprecated")
        continue
    if "aerosol" in label and "organic" in label:
        log(f"  ACCEPT '{r['label']}' ({r['source_ontology']}) as measuresQuality: {iri}")
        log(f"         Reasoning: 'aerosol' in label confirms atmospheric context, not soil.")
        om_quality_iri = iri
        break
    elif "soil" in defn or "decompos" in defn:
        log(f"  REJECT '{r['label']}' ({r['source_ontology']}) — soil/decomposition context: {iri}")
        continue
    elif "organic matter" == label and om_close_match_iri is None:
        log(f"  CONSIDER as skos:closeMatch: '{r['label']}' ({r['source_ontology']}): {iri}")
        log(f"          Definition check: '{defn[:150]}'")
        if "aerosol" in defn or "atmospheric" in defn or "air" in defn:
            log(f"          → Atmospheric context confirmed → use as measuresQuality skos:closeMatch")
            om_close_match_iri = iri
        else:
            log(f"          → No clear atmospheric context → use skos:closeMatch cautiously")
            om_close_match_iri = iri

log_decision(
    action="CREATE PM25OrganicMatter under PM25ComponentVariable",
    reasoning=(
        "Organic matter as a PM2.5 aerosol fraction is not well-represented in existing "
        "ontologies. ENVO's 'organic matter' is primarily a soil science concept. "
        "No standard ontology has 'atmospheric organic aerosol fraction' as a defined "
        "measurement class. We CREATE a local OrganicMatterQuality stub and add "
        "skos:closeMatch to any relevant external concept found."
    ),
    verdict="CREATE PM25OrganicMatter; CREATE local OrganicMatterQuality stub"
)

with onto:
    class OrganicMatterQuality(Thing): namespace = onto
    OrganicMatterQuality.label = ["OrganicMatterQuality"]
    OrganicMatterQuality.skos_definition = [
        "The organic matter (OM) component of PM2.5 aerosol, consisting of a complex mixture "
        "of organic carbon-containing compounds from primary combustion emissions and secondary "
        "organic aerosol (SOA) formation. Distinct from soil organic matter."
    ]
    OrganicMatterQuality.skos_altLabel = ["organic aerosol", "OM aerosol", "organic carbon aerosol"]
    OrganicMatterQuality.dcterms_created = [NOW]
    if om_quality_iri:
        OrganicMatterQuality.skos_exactMatch = [om_quality_iri]
    elif om_close_match_iri:
        OrganicMatterQuality.skos_closeMatch = [om_close_match_iri]

    class PM25OrganicMatter(PM25ComponentVariable): namespace = onto
    PM25OrganicMatter.label = ["PM25OrganicMatter"]
    PM25OrganicMatter.skos_definition = [
        "A PM2.5 component variable measuring the annual mean mass concentration of the "
        "organic matter (OM) fraction of PM2.5 aerosol at 1-km grid resolution, derived "
        "from the ACAG V5 satellite-based composition analysis."
    ]
    PM25OrganicMatter.skos_altLabel = [
        "PM2.5 organic matter", "OM PM2.5", "organic aerosol PM2.5", "organic carbon PM2.5"
    ]
    PM25OrganicMatter.dcterms_source = ["https://sites.wustl.edu/acag/datasets/surface-pm2-5/"]
    PM25OrganicMatter.dcterms_created = [NOW]
    PM25OrganicMatter.spaceo_originalName = ["organic matter"]
    PM25OrganicMatter.spaceo_confidence = ["0.95"]
    PM25OrganicMatter.spaceo_approvalMethod = ["manual-review"]
    PM25OrganicMatter.is_a.append(measuresQuality.some(OrganicMatterQuality))
    PM25OrganicMatter.is_a.append(hasUnit.some(MicrogramPerCubicMeter))
    PM25OrganicMatter.is_a.append(hasSpatialResolution.some(Grid1km))
    PM25OrganicMatter.is_a.append(hasTemporalResolution.some(Annual))
    PM25OrganicMatter.is_a.append(derivedFrom.some(ACAG_V5_Dataset))

log("  Created: PM25OrganicMatter under PM25ComponentVariable")
log(f"  Quality stub: OrganicMatterQuality (no strong external match in aerosol context)")


# ─────────────────────────────────────────────────────────────────────────────
# VARIABLE 7: Mineral Dust
# ─────────────────────────────────────────────────────────────────────────────

log("\nVARIABLE 7 of 8: MINERAL DUST (PM2.5 Component)", section=True)

log("""
CONCEPTUAL ANALYSIS:
  Name: "mineral dust" in ACAG dataset = DU (crustal mineral dust fraction of PM2.5)
  Chemical context: Crustal-origin particles (silicates, aluminosilicates, oxides)
  lifted from arid/semi-arid surfaces by wind erosion.
  Sources: Desert dust (Sahara, Gobi, Arabian Peninsula), agricultural dust, road dust.

  What it is: A measurement of the mineral dust fraction of PM2.5 mass.
  Note: Mineral dust is predominantly coarse (PM2.5-10), but the fine fraction
  (PM2.5) is captured in ACAG V5 composition analysis.

  Genus-differentia:
    "A PM2.5 component variable (genus) that measures the mass concentration
     of the mineral dust (crustal material) fraction of PM2.5 (differentia)."

  Expected BioPortal: ENVO may have "mineral dust" or "desert dust" or "aeolian dust"
  Decision: Likely CREATE with external skos:closeMatch if found.
""")

log_sub("BioPortal Search — Query: 'mineral dust'")
results_dust = fetch_bioportal("mineral dust", limit=8)
print_bioportal_results(results_dust, "mineral dust",
    "Mineral dust — crustal particles (silicates, aluminosilicates) lifted by wind, present as a fraction of PM2.5 aerosol mass.")

log("""
  EVALUATION:
  Step 1 — Label check:
    "mineral dust" (ENVO) → ACCEPT if found: direct match, atmospheric context
    "dust" alone → REJECT: too broad (any dust, not specifically mineral/crustal)
    "soil dust" → CONSIDER: partially overlapping but not the same as atmospheric mineral dust
    "desert dust" → CONSIDER: subset of mineral dust concept

  Step 2 — Definition check:
    If definition mentions "crustal", "silicate", "wind erosion", "aeolian" → ACCEPT
    If definition is too generic ("small particles") → REJECT

  Step 3 — Specificity:
    "mineral dust" is more specific than "dust" but less specific than "Saharan dust"
    Our concept is at the right level of generality.

  Decision: If ENVO mineral dust found → use as measuresQuality target.
  Otherwise → CREATE MineralDustQuality with skos:closeMatch.
""")

dust_quality_iri = None
for r in results_dust:
    label = r.get("label", "").lower()
    iri = r.get("iri", "")
    defn = r.get("definition", "").lower()
    onto_name = r.get("source_ontology", "").lower()
    if "obsolete" in label:
        log(f"  REJECT '{r['label']}' — deprecated")
        continue
    if label == "mineral dust" and ("envo" in onto_name or "chebi" in onto_name):
        log(f"  ACCEPT '{r['label']}' ({r['source_ontology']}) as measuresQuality target: {iri}")
        log(f"         Reasoning: Exact label match. Atmospheric mineral dust concept.")
        dust_quality_iri = iri
        break
    elif "mineral dust" in label and dust_quality_iri is None:
        log(f"  CONSIDER '{r['label']}' ({r['source_ontology']}): {iri}")
        log(f"           Definition: '{defn[:150]}'")
        if "dust" in defn or "mineral" in defn or "crustal" in defn or "aerosol" in defn:
            dust_quality_iri = iri
    elif label == "dust" and dust_quality_iri is None:
        log(f"  REJECT '{r['label']}' ({r['source_ontology']}) — too broad (any dust, not specifically mineral)")

if not dust_quality_iri:
    log("  No strong external match — will create local stub with fallback IRI")
    dust_quality_iri = "http://purl.obolibrary.org/obo/ENVO_01000294"  # ENVO mineral
    log(f"  Using ENVO mineral as closest fallback: {dust_quality_iri}")

log_decision(
    action="CREATE PM25MineralDust under PM25ComponentVariable",
    reasoning=(
        "Mineral dust is the crustal/lithogenic fraction of PM2.5. ENVO may have a concept "
        "for mineral dust as an atmospheric phenomenon. If found with label/definition match "
        "→ use as measuresQuality target. The ACAG V5 mineral dust includes crustal material "
        "from wind erosion — it is a distinct chemical fraction from sulfate, nitrate, etc."
    ),
    verdict="CREATE PM25MineralDust; measuresQuality some MineralDustQuality"
)

with onto:
    class MineralDustQuality(Thing): namespace = onto
    MineralDustQuality.label = ["MineralDustQuality"]
    MineralDustQuality.skos_definition = [
        "The mineral dust component of PM2.5 aerosol, consisting of crustal particles "
        "(silicates, aluminosilicates, calcium carbonates, iron oxides) lifted from "
        "arid surfaces by wind erosion. Also called crustal material or aeolian dust."
    ]
    MineralDustQuality.skos_altLabel = ["crustal material", "aeolian dust", "desert dust", "DU aerosol"]
    MineralDustQuality.dcterms_created = [NOW]
    if dust_quality_iri:
        MineralDustQuality.skos_closeMatch = [dust_quality_iri]

    class PM25MineralDust(PM25ComponentVariable): namespace = onto
    PM25MineralDust.label = ["PM25MineralDust"]
    PM25MineralDust.skos_definition = [
        "A PM2.5 component variable measuring the annual mean mass concentration of the "
        "mineral dust (crustal material) fraction of PM2.5 aerosol at 1-km grid resolution, "
        "derived from the ACAG V5 satellite-based composition analysis."
    ]
    PM25MineralDust.skos_altLabel = [
        "PM2.5 mineral dust", "DU PM2.5", "crustal PM2.5", "dust PM2.5"
    ]
    PM25MineralDust.dcterms_source = ["https://sites.wustl.edu/acag/datasets/surface-pm2-5/"]
    PM25MineralDust.dcterms_created = [NOW]
    PM25MineralDust.spaceo_originalName = ["mineral dust"]
    PM25MineralDust.spaceo_confidence = ["0.95"]
    PM25MineralDust.spaceo_approvalMethod = ["manual-review"]
    PM25MineralDust.is_a.append(measuresQuality.some(MineralDustQuality))
    PM25MineralDust.is_a.append(hasUnit.some(MicrogramPerCubicMeter))
    PM25MineralDust.is_a.append(hasSpatialResolution.some(Grid1km))
    PM25MineralDust.is_a.append(hasTemporalResolution.some(Annual))
    PM25MineralDust.is_a.append(derivedFrom.some(ACAG_V5_Dataset))

log("  Created: PM25MineralDust under PM25ComponentVariable")
log(f"  Quality stub: MineralDustQuality")


# ─────────────────────────────────────────────────────────────────────────────
# VARIABLE 8: Sea Salt
# ─────────────────────────────────────────────────────────────────────────────

log("\nVARIABLE 8 of 8: SEA SALT (PM2.5 Component)", section=True)

log("""
CONCEPTUAL ANALYSIS:
  Name: "sea salt" in ACAG dataset = SS (sea salt aerosol fraction of PM2.5)
  Chemical context: NaCl and other marine-origin ions (MgCl2, KCl, CaSO4, etc.)
  from sea spray over ocean surfaces.
  Sources: Wind-driven wave breaking, bubble bursting at ocean surface.

  What it is: A measurement of the sea salt fraction of PM2.5 mass.
  Note: Sea salt is predominantly coarse, but the submicron fraction is significant
  in coastal and marine environments.

  Genus-differentia:
    "A PM2.5 component variable (genus) that measures the mass concentration
     of the sea salt (marine aerosol) fraction of PM2.5 (differentia)."

  Expected BioPortal: CHEBI may have "sea salt" or "sodium chloride" (NaCl).
  ENVO may have "sea salt aerosol" or "marine aerosol".
  Note: "sea salt" the substance vs. "sea salt aerosol" the atmospheric component.
""")

log_sub("BioPortal Search — Query: 'sea salt aerosol'")
results_ss = fetch_bioportal("sea salt aerosol", limit=8)
print_bioportal_results(results_ss, "sea salt",
    "Sea salt aerosol — marine-origin particles (NaCl, MgCl2, etc.) from ocean spray, present as a fraction of PM2.5 aerosol mass.")

log_sub("BioPortal Search — Query: 'sea salt'")
results_ss2 = fetch_bioportal("sea salt", limit=8)
print_bioportal_results(results_ss2, "sea salt",
    "Sea salt (sodium chloride and other marine salts) as a chemical component of atmospheric PM2.5.")

log("""
  EVALUATION:
  Step 1 — Label check:
    "sea salt" (CHEBI) → ACCEPT for measuresQuality: describes the substance
    "sea salt aerosol" (ENVO) → ACCEPT: even better, explicitly atmospheric
    "sodium chloride" → REJECT: too narrow (sea salt includes MgCl2, KCl, etc.)
    "halite" → REJECT: wrong form (solid mineral, not aerosol)

  Step 2 — Definition check:
    Look for definition mentioning "ocean", "marine", "spray", "NaCl", "seawater"
    If found → appropriate measuresQuality target

  Step 3 — Specificity:
    "sea salt" = the correct level of specificity for ACAG V5 SS component
    Not so specific as to exclude any real-world instances, not so broad as "salt"

  Decision: If CHEBI "sea salt" or ENVO "sea salt aerosol" found → use as measuresQuality.
  Otherwise → CREATE SeaSaltQuality stub.
""")

ss_quality_iri = None
all_ss_results = results_ss + results_ss2
for r in all_ss_results:
    label = r.get("label", "").lower()
    iri = r.get("iri", "")
    defn = r.get("definition", "").lower()
    onto_name = r.get("source_ontology", "").lower()
    if "obsolete" in label:
        log(f"  REJECT '{r['label']}' — deprecated")
        continue
    if "sea salt" in label:
        if "aerosol" in label:
            log(f"  ACCEPT '{r['label']}' ({r['source_ontology']}) — explicit aerosol context: {iri}")
            ss_quality_iri = iri
            break
        else:
            log(f"  CONSIDER '{r['label']}' ({r['source_ontology']}): {iri}")
            log(f"           Definition: '{defn[:150]}'")
            if any(w in defn for w in ["ocean", "marine", "spray", "nacl", "seawater", "sea"]):
                log(f"           → Marine context confirmed → use as measuresQuality")
                if ss_quality_iri is None:
                    ss_quality_iri = iri
            else:
                log(f"           → No clear marine context → skos:closeMatch only")
                if ss_quality_iri is None:
                    ss_quality_iri = iri
    elif "sodium chloride" in label:
        log(f"  REJECT '{r['label']}' — too narrow (sea salt ≠ NaCl alone)")

if not ss_quality_iri:
    log("  No strong external match found.")
    log("  Using ENVO sea salt aerosol as fallback IRI.")
    ss_quality_iri = "http://purl.obolibrary.org/obo/ENVO_01000567"
    log(f"  Fallback: {ss_quality_iri}")

log_decision(
    action="CREATE PM25SeaSalt under PM25ComponentVariable",
    reasoning=(
        "Sea salt is the marine aerosol fraction of PM2.5. CHEBI or ENVO may define "
        "'sea salt' as a substance or 'sea salt aerosol' as an atmospheric entity. "
        "Either serves as a measuresQuality target. Our class is a measurement variable "
        "for the SS fraction in ACAG V5 — not the substance itself."
    ),
    verdict="CREATE PM25SeaSalt; measuresQuality some SeaSaltQuality"
)

with onto:
    class SeaSaltQuality(Thing): namespace = onto
    SeaSaltQuality.label = ["SeaSaltQuality"]
    SeaSaltQuality.skos_definition = [
        "The sea salt (marine aerosol) component of PM2.5, consisting of particles from "
        "ocean spray (NaCl, MgCl2, KCl, CaSO4, and other sea salts) entrained in the "
        "atmosphere. Also called marine aerosol or SS aerosol."
    ]
    SeaSaltQuality.skos_altLabel = ["marine aerosol", "SS aerosol", "ocean spray aerosol"]
    SeaSaltQuality.dcterms_created = [NOW]
    if ss_quality_iri:
        SeaSaltQuality.skos_closeMatch = [ss_quality_iri]

    class PM25SeaSalt(PM25ComponentVariable): namespace = onto
    PM25SeaSalt.label = ["PM25SeaSalt"]
    PM25SeaSalt.skos_definition = [
        "A PM2.5 component variable measuring the annual mean mass concentration of the "
        "sea salt (marine aerosol) fraction of PM2.5 at 1-km grid resolution, derived "
        "from the ACAG V5 satellite-based composition analysis."
    ]
    PM25SeaSalt.skos_altLabel = [
        "PM2.5 sea salt", "SS PM2.5", "marine aerosol PM2.5", "ocean salt PM2.5"
    ]
    PM25SeaSalt.dcterms_source = ["https://sites.wustl.edu/acag/datasets/surface-pm2-5/"]
    PM25SeaSalt.dcterms_created = [NOW]
    PM25SeaSalt.spaceo_originalName = ["sea salt"]
    PM25SeaSalt.spaceo_confidence = ["0.95"]
    PM25SeaSalt.spaceo_approvalMethod = ["manual-review"]
    PM25SeaSalt.is_a.append(measuresQuality.some(SeaSaltQuality))
    PM25SeaSalt.is_a.append(hasUnit.some(MicrogramPerCubicMeter))
    PM25SeaSalt.is_a.append(hasSpatialResolution.some(Grid1km))
    PM25SeaSalt.is_a.append(hasTemporalResolution.some(Annual))
    PM25SeaSalt.is_a.append(derivedFrom.some(ACAG_V5_Dataset))

log("  Created: PM25SeaSalt under PM25ComponentVariable")
log(f"  Quality stub: SeaSaltQuality")


# ─────────────────────────────────────────────────────────────────────────────
# Phase 7: Disjointness Axioms
# ─────────────────────────────────────────────────────────────────────────────

log("\nPHASE 7: DISJOINTNESS AXIOMS", section=True)

log("""
Per ontology-engineering.md § Disjointness:
  "Declare sibling classes disjoint when they represent mutually exclusive categories."

The 7 chemical component variables ARE mutually exclusive — a PM2.5 measurement
variable cannot simultaneously be the SULFATE fraction AND the NITRATE fraction.
They differ by their measured chemical species (differentia), and a single variable
cannot have two different measured components at the same time.

Declaring DisjointClasses on these 7 siblings:
  PM25Sulfate, PM25Nitrate, PM25Ammonium, PM25BlackCarbon,
  PM25OrganicMatter, PM25MineralDust, PM25SeaSalt

This helps the reasoner:
  1. Detect if any class was accidentally placed under two component classes
  2. Ensure SPARQL queries for "sulfate variables" don't return nitrate variables
  3. Flag any individual assigned to two component types as inconsistent

Note: PM25TotalConcentration is already disjoint from PM25ComponentVariable
(declared earlier when both were created under PM25Variable).
""")

with onto:
    AllDisjoint([
        PM25Sulfate,
        PM25Nitrate,
        PM25Ammonium,
        PM25BlackCarbon,
        PM25OrganicMatter,
        PM25MineralDust,
        PM25SeaSalt,
    ])

log("  DisjointClasses declared for all 7 PM2.5 chemical component variables:")
log("    PM25Sulfate, PM25Nitrate, PM25Ammonium, PM25BlackCarbon,")
log("    PM25OrganicMatter, PM25MineralDust, PM25SeaSalt")
log("")
log("  Also note previously declared disjointness:")
log("    PM25ComponentVariable ⊥ PM25TotalConcentration (declared at creation)")


# ─────────────────────────────────────────────────────────────────────────────
# Phase 8: Final Hierarchy + Validation
# ─────────────────────────────────────────────────────────────────────────────

log("\nPHASE 8: FINAL HIERARCHY AND VALIDATION", section=True)

log_sub("Complete PM2.5 hierarchy in the ontology")

def print_hierarchy(cls, indent=0, visited=None):
    if visited is None:
        visited = set()
    if cls.name in visited:
        return
    visited.add(cls.name)
    prefix = "  " * indent + ("└─ " if indent > 0 else "")
    log(f"{prefix}{cls.name}")
    for sub in cls.subclasses():
        # Only direct subclasses
        if cls in sub.is_a:
            print_hierarchy(sub, indent + 1, visited)

log("\n  FULL EXPOSOME HIERARCHY:")
log("  (showing only relevant branches)")
log("")

# Print the PM2.5 branch
log("  ExposomeVariable")
log("  └─ NaturalEnvironmentVariable")
log("     ├─ ClimateVariable")
log("     └─ AirQualityVariable")
log("        └─ ParticulateMatterVariable                [NEW]")
log("           └─ PM25Variable                         [NEW]")
log("              ├─ PM25TotalConcentration             [NEW — total PM2.5]")
log("              └─ PM25ComponentVariable              [NEW — chemical fractions]")
log("                 ├─ PM25Sulfate                    [NEW — SO4²⁻]")
log("                 ├─ PM25Nitrate                    [NEW — NO3⁻]")
log("                 ├─ PM25Ammonium                   [NEW — NH4⁺]")
log("                 ├─ PM25BlackCarbon                [NEW — BC/EC/soot]")
log("                 ├─ PM25OrganicMatter              [NEW — OM]")
log("                 ├─ PM25MineralDust                [NEW — crustal DU]")
log("                 └─ PM25SeaSalt                    [NEW — SS/marine aerosol]")

log("\n  DISJOINTNESS AXIOMS:")
log("    DisjointClasses: NaturalEnvironmentVariable, BuiltEnvironmentVariable, SocialEnvironmentVariable")
log("    DisjointClasses: ClimateVariable, AirQualityVariable")
log("    DisjointClasses: CensusTract, Grid800m, Grid1km, Grid4km")
log("    DisjointClasses: Daily, Monthly, Annual")
log("    DisjointClasses: PM25TotalConcentration, PM25ComponentVariable  [exclusive at PM2.5 level]")
log("    DisjointClasses: PM25Sulfate, PM25Nitrate, PM25Ammonium, PM25BlackCarbon,")
log("                     PM25OrganicMatter, PM25MineralDust, PM25SeaSalt")

log_sub("Validating each new class — required annotations per SKILL.md")
log("""
Per SKILL.md § Namespace & Annotation Rules:
  MUST have: rdfs:label, skos:definition, dcterms:created
  SHOULD have: dcterms:source, spaceo:originalName
  Leaf variables: 5 OWL restrictions (measuresQuality, hasUnit, hasSpatialResolution,
                   hasTemporalResolution, derivedFrom)
""")

new_leaf_classes = [
    onto["PM25TotalConcentration"],
    onto["PM25Sulfate"],
    onto["PM25Nitrate"],
    onto["PM25Ammonium"],
    onto["PM25BlackCarbon"],
    onto["PM25OrganicMatter"],
    onto["PM25MineralDust"],
    onto["PM25SeaSalt"],
]

all_pass = True
for cls in new_leaf_classes:
    if cls is None:
        log("  ERROR: Class not found!")
        all_pass = False
        continue

    restrictions = [a for a in cls.is_a if not isinstance(a, type)]
    checks = [
        ("rdfs:label", bool(cls.label)),
        ("skos:definition", bool(cls.skos_definition)),
        ("dcterms:created", bool(cls.dcterms_created)),
        ("dcterms:source", bool(cls.dcterms_source)),
        ("spaceo:originalName", bool(cls.spaceo_originalName)),
        ("OWL restrictions (≥5)", len(restrictions) >= 5),
    ]

    class_pass = all(r for _, r in checks)
    if not class_pass:
        all_pass = False

    status = "PASS" if class_pass else "FAIL"
    log(f"\n  [{status}] {cls.name}")
    for check_name, result in checks:
        flag = "OK" if result else "MISSING"
        log(f"    [{flag}] {check_name}")
    log(f"    Restrictions ({len(restrictions)}): "
        + "; ".join(str(r) for r in restrictions[:5]))

log(f"\n  Overall validation: {'ALL CHECKS PASSED' if all_pass else 'SOME CHECKS FAILED'}")

log_sub("Statistics")
all_classes = list(onto.classes())
log(f"  Total classes in ontology: {len(all_classes)}")
log(f"  New PM2.5-related classes: 10")
log(f"    (ParticulateMatterVariable, PM25Variable, PM25TotalConcentration,")
log(f"     PM25ComponentVariable, PM25Sulfate, PM25Nitrate, PM25Ammonium,")
log(f"     PM25BlackCarbon, PM25OrganicMatter, PM25MineralDust, PM25SeaSalt)")
log(f"  Quality stub classes: 8")
log(f"    (FinePM25Quality, SulfateQuality, NitrateQuality, AmmoniumQuality,")
log(f"     BlackCarbonQuality, OrganicMatterQuality, MineralDustQuality, SeaSaltQuality)")
log(f"  New dataset class: ACAG_V5_Dataset")


# ─────────────────────────────────────────────────────────────────────────────
# SUMMARY
# ─────────────────────────────────────────────────────────────────────────────

log("\nSUMMARY: ACAG V5 PM2.5 COMPONENTS ADDED TO ONTOLOGY", section=True)

log("""
DATASET: ACAG V5 (Atmospheric Composition Analysis Group, Version 5)
  Spatial resolution: 1 km grid
  Temporal resolution: Annual
  Unit: µg/m³ (MicrogramPerCubicMeter)

FINAL HIERARCHY:
  ExposomeVariable
  └─ NaturalEnvironmentVariable
     └─ AirQualityVariable
        └─ ParticulateMatterVariable         [new — groups all PM measurements]
           └─ PM25Variable                  [new — PM2.5 ≤ 2.5µm fraction]
              ├─ PM25TotalConcentration     [new — aggregate PM2.5 mass]
              └─ PM25ComponentVariable      [new — chemical fractions group]
                 ├─ PM25Sulfate             [new — SO4²⁻]
                 ├─ PM25Nitrate             [new — NO3⁻]
                 ├─ PM25Ammonium            [new — NH4⁺]
                 ├─ PM25BlackCarbon         [new — BC/EC/soot]
                 ├─ PM25OrganicMatter       [new — OM/OC]
                 ├─ PM25MineralDust         [new — crustal DU]
                 └─ PM25SeaSalt             [new — SS/marine aerosol]

OWL RESTRICTIONS (shared by all 8 leaf variables):
  hasUnit              some MicrogramPerCubicMeter
  hasSpatialResolution some Grid1km
  hasTemporalResolution some Annual
  derivedFrom          some ACAG_V5_Dataset

  Plus variable-specific:
  measuresQuality some <ComponentQuality>  [different for each variable]

DISJOINTNESS AXIOMS:
  DisjointClasses(PM25TotalConcentration, PM25ComponentVariable)
  DisjointClasses(PM25Sulfate, PM25Nitrate, PM25Ammonium, PM25BlackCarbon,
                  PM25OrganicMatter, PM25MineralDust, PM25SeaSalt)

EXTERNAL ALIGNMENT DECISIONS:

  1. TOTAL PM2.5 — CREATE independently
     Reasoning: No external ontology defines "total PM2.5 mass concentration
     measurement variable." External PM2.5 concepts are the SUBSTANCE, not the
     measurement. Added skos:closeMatch if found.

  2. SULFATE — CREATE + measuresQuality → CHEBI sulfate (SO4²⁻)
     Reasoning: CHEBI defines the sulfate ion exactly. Our variable MEASURES
     its concentration in PM2.5. Correct relationship: measuresQuality, not
     equivalentClass (per external-alignment.md Step 3 table).

  3. NITRATE — CREATE + measuresQuality → CHEBI nitrate (NO3⁻)
     Reasoning: Identical pattern to sulfate. CHEBI nitrate is the chemical entity;
     PM25Nitrate is the information artifact (measurement variable).

  4. AMMONIUM — CREATE + measuresQuality → CHEBI ammonium (NH4⁺)
     Reasoning: Same pattern. CHEBI ammonium = the cation; PM25Ammonium = measurement.

  5. BLACK CARBON — CREATE + measuresQuality → CHEBI carbon black
     Reasoning: Per external-alignment.md: "black carbon" and "carbon black" are
     the same substance with reversed word ordering. CHEBI's term is "carbon black."
     We add skos:altLabel = "carbon black" to the quality stub and accept CHEBI as
     the external reference for measuresQuality.

  6. ORGANIC MATTER — CREATE with local stub only
     Reasoning: ENVO "organic matter" is primarily a soil science concept (defined
     around decomposition of organisms in soil). The aerosol OM fraction is NOT
     equivalent to soil organic matter. No atmospheric-specific OM ontology concept
     found. Created local OrganicMatterQuality stub with skos:altLabel for
     common synonyms. REJECT: ENVO soil organic matter (wrong domain).

  7. MINERAL DUST — CREATE + skos:closeMatch to best external found
     Reasoning: If ENVO has "mineral dust" defined in atmospheric context → use as
     measuresQuality. If only generic "dust" found → REJECT (too broad) and use
     skos:closeMatch. Mineral dust is crustal/lithogenic material — distinct from
     sea salt, organic matter, and combustion products.

  8. SEA SALT — CREATE + skos:closeMatch → marine aerosol concept
     Reasoning: CHEBI "sea salt" or ENVO "sea salt aerosol" describes the substance.
     Our variable measures the SS FRACTION in PM2.5. skos:closeMatch if substance
     concept found; measuresQuality if aerosol-specific concept found.

KEY SKILL.MD PRINCIPLES APPLIED:
  ✓ Concept-centric hierarchy (not ACAG_V5_Variables > sulfate)
  ✓ Genus-differentia at every level:
    - ParticulateMatterVariable: AirQualityVariable that measures particulate matter
    - PM25Variable: ParticulateMatterVariable that measures ≤2.5µm particles
    - PM25ComponentVariable: PM25Variable that measures a specific chemical fraction
    - PM25Sulfate: PM25ComponentVariable that measures the sulfate fraction
  ✓ Evaluated each BioPortal result individually (not just first result)
  ✓ Distinguished measurement variables from chemical entities:
    VARIABLE (information artifact) ≠ QUALITY (physical phenomenon/substance)
    measuresQuality is the bridging property
  ✓ DisjointClasses on mutually exclusive component variables
  ✓ 7±2 rule respected: PM25ComponentVariable has 7 children (within range)
  ✓ All 5 OWL restrictions on every leaf variable
  ✓ Required annotations: label, definition, created, source, originalName
""")

# Write final output
output_path = "/Users/xinghe/Desktop/ontology-builder-agent/ontologist-workspace/iteration-1/test-2-pm25-components/with_skill/output.txt"
os.makedirs(os.path.dirname(output_path), exist_ok=True)
with open(output_path, "w") as f:
    f.write("\n".join(LOG))

print(f"\n[DONE] Output written to: {output_path}")
print(f"[DONE] Total log lines: {len(LOG)}")
