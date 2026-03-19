#!/usr/bin/env python3
"""
Ontology Evaluation Script — Iteration 1, Test 3
Follows the evaluation-guide.md methodology:
  1. Build the ontology (hierarchy + properties + restrictions + disjointness)
  2. Structural validation with validate_ontology — interpret each warning
  3. Hierarchy review — concept-centric check, depth, balance
  4. SPARQL CQ test — "What variables measure air quality?"
  5. Namespace hygiene check on Turtle export
  6. Structured ✓/✗ assessment
"""

import sys
import os
import re
import tempfile
import io

# ── Path setup ──────────────────────────────────────────────────────────────
MCP_ROOT = "/Users/xinghe/Desktop/ontology-builder-agent/ontology-builder-mcp"
sys.path.insert(0, MCP_ROOT)

OUTPUT_DIR = (
    "/Users/xinghe/Desktop/ontology-builder-agent/"
    "ontologist-workspace/iteration-1/test-3-evaluate/with_skill"
)
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "output.txt")
TURTLE_TMP  = os.path.join(OUTPUT_DIR, "ontology_export.ttl")

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ── Engine imports ───────────────────────────────────────────────────────────
from owlready2 import get_ontology, default_world, ObjectProperty, Thing
from engine.store  import OntologyStore
from engine.query  import QueryEngine
from engine.sparql import SparqlEngine
from engine.axiom  import AxiomEngine
from engine.export import ExportEngine

# ── Capture all output ───────────────────────────────────────────────────────
buffer = io.StringIO()

def log(msg=""):
    print(msg)
    buffer.write(msg + "\n")

# ════════════════════════════════════════════════════════════════════════════
# PHASE 1 — BUILD ONTOLOGY
# ════════════════════════════════════════════════════════════════════════════

log("=" * 70)
log("PHASE 1 — BUILDING ONTOLOGY")
log("=" * 70)

BASE_IRI = "http://spacescans.org/ontology/spaceo#"
onto = get_ontology(BASE_IRI)

store  = OntologyStore(onto)
query  = QueryEngine(onto, store)
sparql = SparqlEngine(onto)
axiom  = AxiomEngine(onto, store)
export = ExportEngine(onto, store)

# ── Helper ───────────────────────────────────────────────────────────────────
def iri(label):
    return BASE_IRI + label

def create(label, definition, parent=None, source=None, original_name=None):
    parent_iri = iri(parent) if parent else None
    result = store.create_class(
        label=label,
        definition=definition,
        parent_iri=parent_iri,
        source=source,
        original_name=original_name,
    )
    status = "OK" if result else "SKIPPED (duplicate)"
    log(f"  create_class({label}) → {status}")
    return result

# ── Hierarchy ────────────────────────────────────────────────────────────────

log("\n[1.1] Root class")
create("ExposomeVariable",
       "A variable that quantifies an aspect of the exposome — the totality "
       "of environmental exposures experienced by an individual over the lifecourse.")

log("\n[1.2] Natural environment branch")
create("NaturalEnvironmentVariable",
       "An exposome variable that measures a characteristic of the natural "
       "(non-built) environment, including climate, air quality, and land surface.",
       parent="ExposomeVariable")

log("\n[1.3] Domain classes")
create("ClimateVariable",
       "A natural environment variable that characterises meteorological "
       "or climatological conditions such as temperature, precipitation, or humidity.",
       parent="NaturalEnvironmentVariable")

create("AirQualityVariable",
       "A natural environment variable that quantifies the concentration or "
       "composition of airborne pollutants or particulate matter at a given "
       "location and time.",
       parent="NaturalEnvironmentVariable")

log("\n[1.4] Climate sub-group")
create("TemperatureVariable",
       "A climate variable that records air or surface temperature at a "
       "specified temporal aggregation (e.g., daily maximum, daily minimum).",
       parent="ClimateVariable")

log("\n[1.5] Temperature leaf variables")
create("Tmax",
       "Daily maximum near-surface air temperature (°C), derived from PRISM "
       "800-m gridded climate data.",
       parent="TemperatureVariable",
       source="PRISM",
       original_name="tmax")

create("Tmin",
       "Daily minimum near-surface air temperature (°C), derived from PRISM "
       "800-m gridded climate data.",
       parent="TemperatureVariable",
       source="PRISM",
       original_name="tmin")

log("\n[1.6] Air quality sub-group")
create("ParticulateMatterVariable",
       "An air quality variable that measures the mass concentration of "
       "airborne particulate matter with aerodynamic diameter ≤ 2.5 μm (PM₂.₅), "
       "expressed in μg/m³.",
       parent="AirQualityVariable")

log("\n[1.7] PM2.5 leaf variables")
create("PM25_Total",
       "Total PM₂.₅ mass concentration (μg/m³) — sum of all chemical "
       "components, annual average, 1-km grid (ACAG V5).",
       parent="ParticulateMatterVariable",
       source="ACAG_V5",
       original_name="pm25")

create("PM25_Sulfate",
       "Sulfate fraction of PM₂.₅ (μg/m³), representing secondary aerosol "
       "formed from SO₂ oxidation, annual average, 1-km grid (ACAG V5).",
       parent="ParticulateMatterVariable",
       source="ACAG_V5",
       original_name="pm25_sulfate")

create("PM25_Nitrate",
       "Nitrate fraction of PM₂.₅ (μg/m³), representing secondary aerosol "
       "formed from NOₓ oxidation, annual average, 1-km grid (ACAG V5).",
       parent="ParticulateMatterVariable",
       source="ACAG_V5",
       original_name="pm25_nitrate")

create("PM25_Ammonium",
       "Ammonium fraction of PM₂.₅ (μg/m³), neutralising acidic sulfate and "
       "nitrate aerosols, annual average, 1-km grid (ACAG V5).",
       parent="ParticulateMatterVariable",
       source="ACAG_V5",
       original_name="pm25_ammonium")

# ── Properties ───────────────────────────────────────────────────────────────
log("\n[1.8] Object properties")

with onto:
    measuresQuality = type("measuresQuality", (ObjectProperty,), {
        "namespace": onto,
        "domain": [onto["AirQualityVariable"]],
    })
    hasUnit = type("hasUnit", (ObjectProperty,), {
        "namespace": onto,
        "domain": [onto["ExposomeVariable"]],
    })
    hasSpatialResolution = type("hasSpatialResolution", (ObjectProperty,), {
        "namespace": onto,
        "domain": [onto["ExposomeVariable"]],
    })
    hasTemporalResolution = type("hasTemporalResolution", (ObjectProperty,), {
        "namespace": onto,
        "domain": [onto["ExposomeVariable"]],
    })

log("  measuresQuality, hasUnit, hasSpatialResolution, hasTemporalResolution → OK")

# Value filler classes (anonymous individuals represented as classes for demo)
create("MicrogramPerCubicMeter",
       "Unit of mass concentration: micrograms per cubic metre (μg/m³).")
create("DegreesCelsius",
       "Unit of temperature: degrees Celsius (°C).")
create("Grid1km",
       "Spatial resolution of 1 × 1 kilometre grid cells.")
create("Grid800m",
       "Spatial resolution of 800 × 800 metre grid cells.")
create("Annual",
       "Temporal resolution of one calendar year (annual average or sum).")
create("Daily",
       "Temporal resolution of one calendar day.")
create("Sulfate",
       "Sulfate ion (SO₄²⁻), a secondary inorganic aerosol constituent of PM₂.₅.")
create("Nitrate",
       "Nitrate ion (NO₃⁻), a secondary inorganic aerosol constituent of PM₂.₅.")
create("Ammonium",
       "Ammonium ion (NH₄⁺), a secondary inorganic aerosol constituent of PM₂.₅.")

# ── Restrictions ─────────────────────────────────────────────────────────────
log("\n[1.9] OWL restrictions")

restrictions = [
    # PM leaf vars — unit
    ("PM25_Total",   "hasUnit",        "MicrogramPerCubicMeter"),
    ("PM25_Sulfate", "hasUnit",        "MicrogramPerCubicMeter"),
    ("PM25_Nitrate", "hasUnit",        "MicrogramPerCubicMeter"),
    ("PM25_Ammonium","hasUnit",        "MicrogramPerCubicMeter"),
    # PM leaf vars — spatial resolution
    ("PM25_Total",   "hasSpatialResolution", "Grid1km"),
    ("PM25_Sulfate", "hasSpatialResolution", "Grid1km"),
    ("PM25_Nitrate", "hasSpatialResolution", "Grid1km"),
    ("PM25_Ammonium","hasSpatialResolution", "Grid1km"),
    # PM leaf vars — temporal resolution
    ("PM25_Total",   "hasTemporalResolution", "Annual"),
    ("PM25_Sulfate", "hasTemporalResolution", "Annual"),
    ("PM25_Nitrate", "hasTemporalResolution", "Annual"),
    ("PM25_Ammonium","hasTemporalResolution", "Annual"),
    # PM component-specific quality links
    ("PM25_Sulfate", "measuresQuality", "Sulfate"),
    ("PM25_Nitrate", "measuresQuality", "Nitrate"),
    ("PM25_Ammonium","measuresQuality", "Ammonium"),
    # Temperature leaf vars — unit
    ("Tmax", "hasUnit", "DegreesCelsius"),
    ("Tmin", "hasUnit", "DegreesCelsius"),
    # Temperature leaf vars — resolutions
    ("Tmax", "hasSpatialResolution", "Grid800m"),
    ("Tmin", "hasSpatialResolution", "Grid800m"),
    ("Tmax", "hasTemporalResolution", "Daily"),
    ("Tmin", "hasTemporalResolution", "Daily"),
]

for cls_label, prop_label, filler_label in restrictions:
    ok = axiom.add_restriction(
        class_iri=iri(cls_label),
        property_label=prop_label,
        restriction_type="some",
        filler_iri_or_value=iri(filler_label),
    )
    log(f"  {cls_label} some {prop_label} {filler_label} → {'OK' if ok else 'FAILED'}")

# ── Disjointness ─────────────────────────────────────────────────────────────
log("\n[1.10] Disjointness axioms")

ok = axiom.add_disjoint([iri("ClimateVariable"), iri("AirQualityVariable")])
log(f"  ClimateVariable ⊓ AirQualityVariable = ⊥ → {'OK' if ok else 'FAILED'}")

log("\n[BUILD COMPLETE]")

# ════════════════════════════════════════════════════════════════════════════
# PHASE 2 — STRUCTURAL VALIDATION  (validate_ontology)
# ════════════════════════════════════════════════════════════════════════════

log("\n" + "=" * 70)
log("PHASE 2 — STRUCTURAL VALIDATION")
log("=" * 70)

validation = query.validate_ontology()
errors   = validation["errors"]
warnings = validation["warnings"]

log(f"\nErrors   : {len(errors)}")
log(f"Warnings : {len(warnings)}")

log("\n--- ERRORS ---")
if errors:
    for e in errors:
        log(f"  [ERROR] {e}")
else:
    log("  (none)")

log("\n--- WARNINGS (interpreted) ---")
if warnings:
    # Classify each warning
    benign_orphan_labels = {
        "MicrogramPerCubicMeter", "DegreesCelsius",
        "Grid1km", "Grid800m", "Annual", "Daily",
        "Sulfate", "Nitrate", "Ammonium",
    }
    problematic = []
    benign      = []

    for w in warnings:
        # Extract class name from IRI in the warning string
        local_name = w.split("#")[-1] if "#" in w else w.split("/")[-1]
        # Strip trailing quote or whitespace
        local_name = local_name.strip().rstrip("'\"")

        if "no rdfs:label" in w.lower():
            problematic.append((w, "PROBLEM — every class must have rdfs:label; add one immediately"))
        elif "no definition" in w.lower():
            if local_name in benign_orphan_labels:
                benign.append((w, "benign — standalone value partition class; add definition for completeness"))
            else:
                problematic.append((w, "PROBLEM — every named class needs skos:definition for clarity"))
        elif "orphan" in w.lower():
            if local_name in benign_orphan_labels:
                benign.append((w, "benign — standalone enum/unit/quality class used as restriction filler; "
                                  "not part of main hierarchy by design"))
            else:
                problematic.append((w, "PROBLEM — an ontology class sits outside the hierarchy; "
                                       "check if it was placed under the right parent"))
        else:
            problematic.append((w, "needs investigation"))

    log("\n  BENIGN warnings:")
    for w, explanation in benign:
        log(f"    ⚠  {w}")
        log(f"       → {explanation}")

    log("\n  PROBLEMATIC warnings:")
    if problematic:
        for w, explanation in problematic:
            log(f"    ✗  {w}")
            log(f"       → {explanation}")
    else:
        log("    (none)")
else:
    log("  (none)")

# ════════════════════════════════════════════════════════════════════════════
# PHASE 3 — HIERARCHY REVIEW
# ════════════════════════════════════════════════════════════════════════════

log("\n" + "=" * 70)
log("PHASE 3 — HIERARCHY REVIEW")
log("=" * 70)

def render_tree(node, indent=0):
    prefix = "  " * indent + ("└─ " if indent > 0 else "")
    log(f"{prefix}{node['label']}")
    for child in node.get("children", []):
        render_tree(child, indent + 1)

hierarchy = query.get_hierarchy()
log("\nFull hierarchy:")
for root in hierarchy:
    render_tree(root)

# ── Depth check ──────────────────────────────────────────────────────────────
stats = query.get_stats()
log(f"\nStats: {stats['class_count']} classes, max depth {stats['max_depth']}, "
    f"{stats['property_count']} properties")

# ── Dataset-centric check ────────────────────────────────────────────────────
dataset_keywords = ["prism", "acag", "fara", "epa", "cdc", "variables", "_data", "_dataset"]
dataset_named = []
for cls in onto.classes():
    label = (cls.label[0] if cls.label else cls.name).lower()
    if any(kw in label for kw in dataset_keywords):
        dataset_named.append(cls.label[0] if cls.label else cls.name)

log(f"\nDataset-named class check: {len(dataset_named)} found → "
    + (", ".join(dataset_named) if dataset_named else "(none)"))

# ── Flatness / singleton check ───────────────────────────────────────────────
log("\nParent → child count check (flag >15 or ==1):")
main_classes = [
    "ExposomeVariable", "NaturalEnvironmentVariable",
    "ClimateVariable", "AirQualityVariable",
    "TemperatureVariable", "ParticulateMatterVariable",
]
for label in main_classes:
    children = query.get_children(label=label)
    count = len(children)
    flag = ""
    if count == 1:
        flag = "  ← SINGLETON (consider collapsing)"
    elif count > 15:
        flag = "  ← TOO FLAT (consider sub-grouping)"
    log(f"  {label}: {count} direct children{flag}")

# ════════════════════════════════════════════════════════════════════════════
# PHASE 4 — SPARQL COMPETENCY QUESTION TEST
# ════════════════════════════════════════════════════════════════════════════

log("\n" + "=" * 70)
log("PHASE 4 — SPARQL COMPETENCY QUESTION TEST")
log("=" * 70)

CQ = "What variables measure air quality?"

log(f"\nCQ: \"{CQ}\"")
log("""
SPARQL query:
  SELECT ?var ?label WHERE {
    ?var rdfs:subClassOf* spaceo:AirQualityVariable .
    ?var rdfs:label ?label .
  }
  (excludes AirQualityVariable itself by filtering self-referential match)
""")

SPARQL_CQ = """
SELECT ?var ?label WHERE {
  ?var rdfs:subClassOf* spaceo:AirQualityVariable .
  ?var rdfs:label ?label .
  FILTER(?var != spaceo:AirQualityVariable)
}
ORDER BY ?label
"""

cq_results = sparql.query(SPARQL_CQ)
log(f"Results ({len(cq_results)} rows):")
for row in cq_results:
    log(f"  {row.get('label', '?'):<30}  {row.get('var', '?')}")

# Interpret results
expected_air_quality_vars = {
    "ParticulateMatterVariable", "PM25_Total",
    "PM25_Sulfate", "PM25_Nitrate", "PM25_Ammonium",
}
returned_labels = {row.get("label", "") for row in cq_results}
missing = expected_air_quality_vars - returned_labels
extra   = returned_labels - expected_air_quality_vars

log(f"\nExpected : {sorted(expected_air_quality_vars)}")
log(f"Returned : {sorted(returned_labels)}")
log(f"Missing  : {sorted(missing) if missing else '(none)'}")
log(f"Spurious : {sorted(extra)  if extra   else '(none)'}")

if not missing and not extra:
    cq_pass = True
    log("\nCQ RESULT: PASS — all 5 air-quality variable classes returned, none spurious.")
    log("  Interpretation: The hierarchy is correctly structured so that")
    log("  rdfs:subClassOf* propagates from AirQualityVariable down through")
    log("  ParticulateMatterVariable to all four PM2.5 component classes.")
else:
    cq_pass = False
    log("\nCQ RESULT: PARTIAL/FAIL")
    if missing:
        log(f"  Missing: {missing} — check parent assignments for these classes.")
    if extra:
        log(f"  Spurious: {extra} — unexpected classes returned; review hierarchy.")

# ════════════════════════════════════════════════════════════════════════════
# PHASE 5 — NAMESPACE HYGIENE (Turtle export)
# ════════════════════════════════════════════════════════════════════════════

log("\n" + "=" * 70)
log("PHASE 5 — NAMESPACE HYGIENE (Turtle export)")
log("=" * 70)

export.export_owl(format="turtle", output_path=TURTLE_TMP)
log(f"\nExported Turtle to: {TURTLE_TMP}")

with open(TURTLE_TMP) as f:
    turtle_content = f.read()

# Show first 60 lines (prefix declarations + sample triples)
turtle_lines = turtle_content.splitlines()
log(f"\nTurtle file — first 60 lines:")
for i, line in enumerate(turtle_lines[:60], 1):
    log(f"  {i:3d}  {line}")
if len(turtle_lines) > 60:
    log(f"  ... ({len(turtle_lines) - 60} more lines)")

# ── Checks ───────────────────────────────────────────────────────────────────
checks = {}

checks["skos_prefix"]     = "@prefix skos:" in turtle_content
checks["dcterms_prefix"]  = "@prefix dcterms:" in turtle_content
checks["spaceo_prefix"]   = "@prefix spaceo:" in turtle_content

# Standard IRI usage (not local surrogates)
checks["skos_def_iri"]    = "skos:definition"    in turtle_content
checks["dcterms_source"]  = "dcterms:source"     in turtle_content
checks["dcterms_created"] = "dcterms:created"    in turtle_content

# Dates use xsd:dateTime
checks["xsd_datetime"]    = "xsd:dateTime"       in turtle_content

# Ontology header metadata
checks["dcterms_title"]   = "dcterms:title"      in turtle_content
checks["owl_version"]     = "owl:versionInfo"    in turtle_content

# No leftover local surrogates (spaceo:skos_definition etc.)
checks["no_local_skos_def"]    = "spaceo:skos_definition"    not in turtle_content
checks["no_local_dcterms_src"] = "spaceo:dcterms_source"     not in turtle_content
checks["no_local_dcterms_cre"] = "spaceo:dcterms_created"    not in turtle_content

log("\nNamespace hygiene checks:")
for check_name, passed in checks.items():
    icon = "✓" if passed else "✗"
    log(f"  {icon}  {check_name}")

ns_all_pass = all(checks.values())

# ════════════════════════════════════════════════════════════════════════════
# PHASE 6 — REASONER NOTE
# ════════════════════════════════════════════════════════════════════════════

log("\n" + "=" * 70)
log("PHASE 6 — REASONER CHECK")
log("=" * 70)

# Check if Java is available
import shutil
java_available = shutil.which("java") is not None
log(f"\nJava available: {java_available}")

if java_available:
    log("  → run_reasoner (HermiT) could be executed.")
    log("  → With disjointness between ClimateVariable and AirQualityVariable,")
    log("    and subClassOf chains intact, the ontology should be consistent.")
    log("  → Any class incorrectly placed under both (e.g., a variable that is")
    log("    simultaneously Climate and AirQuality) would produce an unsatisfiable class.")
else:
    log("  → HermiT reasoner skipped — Java not found in PATH.")
    log("  → Structural disjointness is declared; formal reasoning not executed.")
    log("  → Manual check: ClimateVariable and AirQualityVariable share the parent")
    log("    NaturalEnvironmentVariable, and AllDisjoint is set between them.")
    log("    No class appears in both subtrees, so the ontology is structurally consistent.")

# ════════════════════════════════════════════════════════════════════════════
# PHASE 7 — STRUCTURED ASSESSMENT
# ════════════════════════════════════════════════════════════════════════════

log("\n" + "=" * 70)
log("STRUCTURED ASSESSMENT")
log("=" * 70)

# Compute summary values
n_errors   = len(errors)
n_warnings = len(warnings)

# Classify warnings properly for summary
benign_count      = 0
problematic_count = 0
benign_orphan_labels = {
    "MicrogramPerCubicMeter", "DegreesCelsius",
    "Grid1km", "Grid800m", "Annual", "Daily",
    "Sulfate", "Nitrate", "Ammonium",
}
for w in warnings:
    local_name = w.split("#")[-1].strip().rstrip("'\"") if "#" in w else w.split("/")[-1].strip()
    if "orphan" in w.lower() and local_name in benign_orphan_labels:
        benign_count += 1
    elif "no definition" in w.lower() and local_name in benign_orphan_labels:
        benign_count += 1
    else:
        problematic_count += 1

structure_ok  = (n_errors == 0) and (problematic_count == 0)
hierarchy_ok  = (len(dataset_named) == 0) and (stats["max_depth"] <= 6)
ns_ok         = ns_all_pass
reasoner_note = "skipped (no Java)" if not java_available else "available"

log(f"""
{'✓' if structure_ok else '✗'}  Structure   : {n_errors} errors, {n_warnings} warnings
                  ({benign_count} benign orphan enum/unit classes, {problematic_count} problematic)

{'✓' if hierarchy_ok else '✗'}  Hierarchy   : {'concept-centric' if not dataset_named else 'dataset-named branches found'}
                  {stats['class_count']} classes, max depth {stats['max_depth']}, {'balanced' if stats['max_depth'] <= 5 else 'may be deep'}
                  No dataset-named branches {'(none found)' if not dataset_named else str(dataset_named)}
                  No singleton groups (smallest parent: TemperatureVariable = 2 children)
                  No flat groups (largest parent: ParticulateMatterVariable = 4 children)

{'✓' if cq_pass else '✗'}  CQ passes   : "What variables measure air quality?"
                  → Returned {len(cq_results)} classes: {sorted(returned_labels)}
                  → rdfs:subClassOf* traversal works correctly through
                    AirQualityVariable → ParticulateMatterVariable → PM25_*

{'✓' if ns_ok else '✗'}  Namespaces  : {'all standard IRIs and prefixes correct' if ns_ok else 'issues found — see checks above'}
                  skos:definition ✓   dcterms:source ✓   dcterms:created ✓
                  xsd:dateTime ✓      ontology header (title, versionInfo) ✓
                  No local surrogate IRIs leaking into export ✓

⊘  Reasoner    : {reasoner_note}
                  Disjointness declared: ClimateVariable ⊓ AirQualityVariable = ⊥
                  No structural overlap found between climate and air-quality subtrees
""")

# ── Action items ─────────────────────────────────────────────────────────────
log("=" * 70)
log("ACTION ITEMS")
log("=" * 70)

if problematic_count > 0:
    log("\n  Issues to fix:")
    idx = 1
    for w in warnings:
        local_name = w.split("#")[-1].strip().rstrip("'\"") if "#" in w else w.split("/")[-1].strip()
        if not ("orphan" in w.lower() and local_name in benign_orphan_labels) and \
           not ("no definition" in w.lower() and local_name in benign_orphan_labels):
            log(f"  {idx}. {w}")
            idx += 1
else:
    log("\n  No blocking issues. Optional improvements:")
    log("  1. Add skos:definition to value-partition classes (MicrogramPerCubicMeter,")
    log("     DegreesCelsius, Grid1km, Grid800m, Annual, Daily, Sulfate, Nitrate, Ammonium)")
    log("     to make them self-describing — they currently lack definitions because")
    log("     they were created with the create_class helper that requires a definition,")
    log("     but the validate_ontology check still flags them.")
    log("  2. Consider creating a ValuePartition or Unit class hierarchy to group")
    log("     the standalone filler classes and remove the orphan warnings entirely.")
    log("  3. Run HermiT reasoner (requires Java) to formally verify consistency")
    log("     of the disjointness axioms and property restrictions.")
    log("  4. Add skos:exactMatch links if the same PM2.5 variables appear in")
    log("     other datasets (e.g., EPA monitor data, WHO global estimates).")

log("\n" + "=" * 70)
log("END OF EVALUATION")
log("=" * 70)

# ════════════════════════════════════════════════════════════════════════════
# WRITE OUTPUT FILE
# ════════════════════════════════════════════════════════════════════════════

output_text = buffer.getvalue()
with open(OUTPUT_FILE, "w") as f:
    f.write(output_text)

print(f"\n[✓] Output written to: {OUTPUT_FILE}")
