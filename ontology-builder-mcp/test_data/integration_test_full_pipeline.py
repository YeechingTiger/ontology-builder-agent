#!/usr/bin/env python3
"""
Full Pipeline Integration Test — 3 sources + 1 extension

Sources:
  1. USDA FARA (Excel) — food access variables at census tract level
  2. PRISM (PDF-extracted) — climate variables at 800m grid
  3. ACAG V5 (simulated) — air quality PM2.5 components at 1km grid

Extension:
  4. EPA Walkability (simulated) — built environment at block group level

For each concept, we log:
  - What was extracted
  - What cross-references were found (BioPortal)
  - What decision was made (reuse/extend/create)
  - Where it was placed in the hierarchy
  - What restrictions/annotations were set

Usage:
  export BIOPORTAL_API_KEY="..."
  .venv/bin/python test_data/integration_test_full_pipeline.py
"""
import os
import sys
import json
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import owlready2
from engine.store import OntologyStore
from engine.query import QueryEngine
from engine.axiom import AxiomEngine
from engine.sparql import SparqlEngine
from engine.pattern import PatternEngine
from engine.export import ExportEngine
from engine.merge import MergeEngine
from engine.xref import XrefEngine

# ============================================================
# Setup
# ============================================================

def log(phase, action, detail="", indent=0):
    """Structured log output."""
    prefix = "  " * indent
    symbols = {
        "SCOPE": "📋", "CAPTURE": "📥", "MODEL": "🏗️",
        "INTEGRATE": "🔗", "EVALUATE": "✅", "RELEASE": "📦",
        "DECISION": "🤔", "CREATED": "✨", "XREF": "🔍",
        "SKIP": "⏭️", "MATCH": "🎯", "RESTRICT": "🔒",
        "DISJOINT": "⊥", "PATTERN": "📐", "SPARQL": "💬",
        "WARN": "⚠️", "ERROR": "❌", "OK": "✓",
    }
    sym = symbols.get(action, "•")
    print(f"{prefix}{sym} [{phase}] {action}: {detail}")


def create_fresh_ontology():
    fd, db_path = tempfile.mkstemp(suffix=".sqlite3")
    os.close(fd)
    os.unlink(db_path)
    world = owlready2.World(filename=db_path)
    onto = world.get_ontology("http://spacescans.org/ontology/spaceo#")
    with onto:
        pass
    return world, onto, db_path


print("=" * 80)
print("CORE ONTOLOGIST AGENT — FULL PIPELINE INTEGRATION TEST")
print("3 sources (FARA + PRISM + ACAG) → extend with EPA Walkability")
print("=" * 80)

world, onto, db_path = create_fresh_ontology()
store = OntologyStore(onto)
query = QueryEngine(onto, store)
axiom = AxiomEngine(onto, store)
sparql = SparqlEngine(onto)
pattern = PatternEngine(onto, store, axiom)
export = ExportEngine(onto, store)
merge = MergeEngine(onto, store)

api_key = os.environ.get("BIOPORTAL_API_KEY", "")
xref = XrefEngine(
    bioportal_api_key=api_key,
    cache_db_path=os.path.join(os.path.dirname(__file__), "integration_cache.sqlite3"),
) if api_key else None

# ============================================================
# PHASE 1: SCOPE — Define upper ontology structure
# ============================================================

print("\n" + "=" * 80)
print("PHASE 1: SCOPE — Define ontology structure and conventions")
print("=" * 80)

log("SCOPE", "DECISION", "Upper ontology: minimal BFO-aligned top categories")
log("SCOPE", "DECISION", "Namespace: http://spacescans.org/ontology/spaceo#")
log("SCOPE", "DECISION", "Naming: CamelCase classes, camelCase properties")

# Create top-level categories
exposome_iri = store.create_class(
    label="ExposomeVariable",
    definition="A variable measuring an aspect of the human exposome",
)
log("SCOPE", "CREATED", f"ExposomeVariable (root) → {exposome_iri}")

nat_env_iri = store.create_class(
    label="NaturalEnvironmentVariable",
    definition="A variable measuring a natural environmental exposure",
    parent_iri=exposome_iri,
)
log("SCOPE", "CREATED", f"NaturalEnvironmentVariable ⊑ ExposomeVariable")

built_env_iri = store.create_class(
    label="BuiltEnvironmentVariable",
    definition="A variable measuring a built environment characteristic",
    parent_iri=exposome_iri,
)
log("SCOPE", "CREATED", f"BuiltEnvironmentVariable ⊑ ExposomeVariable")

social_env_iri = store.create_class(
    label="SocialEnvironmentVariable",
    definition="A variable measuring a social or economic environment exposure",
    parent_iri=exposome_iri,
)
log("SCOPE", "CREATED", f"SocialEnvironmentVariable ⊑ ExposomeVariable")

# Declare top-level domains disjoint
axiom.add_disjoint([nat_env_iri, built_env_iri, social_env_iri])
log("SCOPE", "DISJOINT", "NaturalEnv ⊥ BuiltEnv ⊥ SocialEnv")

# Create core object properties
log("SCOPE", "MODEL", "Creating core object properties...")
store.create_property(label="measuresQuality", domain_iri=exposome_iri, range_type="object", property_type="object")
store.create_property(label="hasUnit", domain_iri=exposome_iri, range_type="object", property_type="object")
store.create_property(label="hasSpatialResolution", domain_iri=exposome_iri, range_type="object", property_type="object")
store.create_property(label="hasTemporalResolution", domain_iri=exposome_iri, range_type="object", property_type="object")
store.create_property(label="derivedFrom", domain_iri=exposome_iri, range_type="object", property_type="object")
log("SCOPE", "OK", "5 object properties created: measuresQuality, hasUnit, hasSpatialResolution, hasTemporalResolution, derivedFrom")

# Create value partitions for spatial and temporal resolution
log("SCOPE", "PATTERN", "Creating SpatialResolution value partition...")
spatial_result = pattern.create_value_partition(
    class_label="SpatialResolution",
    values=["CensusTract", "CensusBlockGroup", "County", "Grid800m", "Grid1km", "Grid4km"],
)
log("SCOPE", "CREATED", f"SpatialResolution enum: {len(spatial_result['individual_iris'])} values")

log("SCOPE", "PATTERN", "Creating TemporalResolution value partition...")
temporal_result = pattern.create_value_partition(
    class_label="TemporalResolution",
    values=["Daily", "Monthly", "Annual", "Static"],
)
log("SCOPE", "CREATED", f"TemporalResolution enum: {len(temporal_result['individual_iris'])} values")

# Create Dataset class for provenance
dataset_cls = store.create_class(label="Dataset", definition="A source dataset")
log("SCOPE", "CREATED", "Dataset class for provenance tracking")

stats = query.get_stats()
log("SCOPE", "OK", f"Scope complete: {stats['class_count']} classes, {stats['property_count']} properties")


# ============================================================
# PHASE 2: CAPTURE SOURCE 1 — USDA FARA (Excel)
# ============================================================

print("\n" + "=" * 80)
print("PHASE 2a: CAPTURE — USDA Food Access Research Atlas (Excel)")
print("=" * 80)

import openpyxl

xlsx_path = os.path.join(os.path.dirname(__file__), "FoodAccessResearchAtlas.xlsx")
if os.path.exists(xlsx_path):
    wb = openpyxl.load_workbook(xlsx_path, read_only=True)
    ws = wb["Variable Lookup"]
    rows = list(ws.iter_rows(values_only=True))
    fara_vars = []
    for row in rows[1:]:
        if row[0] and row[1]:
            fara_vars.append({"name": row[0], "long_name": row[1], "description": row[2] or row[1]})
    wb.close()
    log("CAPTURE", "OK", f"Parsed {len(fara_vars)} variables from USDA FARA Excel")
else:
    log("CAPTURE", "WARN", "FARA Excel not found — using sample data")
    fara_vars = [
        {"name": "lapophalf", "long_name": "Low access pop at 1/2 mile", "description": "Population count beyond 1/2 mile from supermarket"},
        {"name": "lapop1", "long_name": "Low access pop at 1 mile", "description": "Population count beyond 1 mile from supermarket"},
        {"name": "lalowihalf", "long_name": "Low income low access at 1/2 mile", "description": "Low income population count beyond 1/2 mile from supermarket"},
        {"name": "lalowi1", "long_name": "Low income low access at 1 mile", "description": "Low income population count beyond 1 mile from supermarket"},
        {"name": "PovertyRate", "long_name": "Poverty rate", "description": "Share of tract population living below federal poverty threshold"},
        {"name": "MedianFamilyIncome", "long_name": "Median family income", "description": "Tract median family income"},
        {"name": "TractKids", "long_name": "Children population", "description": "Total count of children age 0-17 in tract"},
        {"name": "TractSeniors", "long_name": "Senior population", "description": "Total count of seniors age 65+ in tract"},
        {"name": "TractSNAP", "long_name": "SNAP households", "description": "Housing units receiving SNAP benefits in tract"},
        {"name": "HUNVFlag", "long_name": "No vehicle flag", "description": "Flag for tract with households without vehicle beyond 1/2 mile from supermarket"},
    ]
    log("CAPTURE", "OK", f"Using {len(fara_vars)} sample FARA variables")

# Use only first 20 for the integration test (full 147 would be slow with xref)
fara_subset = fara_vars[:20]
log("CAPTURE", "DECISION", f"Using {len(fara_subset)} variables for integration test")

# Cross-reference key food access concepts
log("CAPTURE", "XREF", "Cross-referencing 'food access' with BioPortal...")
if xref:
    food_results = xref.lookup_bioportal("food access", ontologies=["ExO", "ENVO", "CHEBI", "HHEAR"], limit=5)
    if food_results:
        for r in food_results[:3]:
            log("CAPTURE", "MATCH", f"  {r['label']} ({r['source_ontology']}) — {r['iri'][:60]}", indent=1)
    else:
        log("CAPTURE", "SKIP", "No BioPortal matches for 'food access'")

    food_env_results = xref.lookup_bioportal("food environment", ontologies=["ExO", "ENVO"], limit=3)
    if food_env_results:
        for r in food_env_results[:2]:
            log("CAPTURE", "MATCH", f"  {r['label']} ({r['source_ontology']}) — {r['iri'][:60]}", indent=1)
else:
    log("CAPTURE", "WARN", "No BioPortal API key — skipping cross-reference")

# Model FARA hierarchy
log("MODEL", "DECISION", "FARA variables → SocialEnvironmentVariable > FoodAccess")

food_access_iri = store.create_class(
    label="FoodAccessVariable",
    definition="Variables measuring food access from USDA Food Access Research Atlas",
    parent_iri=social_env_iri,
    source="USDA_FARA",
)
log("MODEL", "CREATED", f"FoodAccessVariable ⊑ SocialEnvironmentVariable")

# Create FARA dataset individual
fara_dataset = store.create_class(label="USDA_FARA_Dataset", definition="USDA Food Access Research Atlas 2019", parent_iri=dataset_cls)

# Sub-group by pattern: distance-based access, demographics, housing, income
distance_group = store.create_class(label="DistanceBasedAccess", definition="Food access measures at distance thresholds",
                                     parent_iri=food_access_iri, source="USDA_FARA")
demo_group = store.create_class(label="TractDemographics", definition="Census tract demographic counts",
                                 parent_iri=food_access_iri, source="USDA_FARA")
income_group = store.create_class(label="IncomeIndicators", definition="Income and poverty indicators",
                                   parent_iri=food_access_iri, source="USDA_FARA")
housing_group = store.create_class(label="HousingIndicators", definition="Housing and vehicle access indicators",
                                    parent_iri=food_access_iri, source="USDA_FARA")

log("MODEL", "CREATED", "4 sub-groups: DistanceBasedAccess, TractDemographics, IncomeIndicators, HousingIndicators")

fara_created = 0
for var in fara_subset:
    name = var["name"]
    desc = var["description"]

    # Classify into group
    name_lower = name.lower()
    if "lapop" in name_lower or "lalowi" in name_lower or "lakids" in name_lower or "laseniors" in name_lower:
        parent = distance_group
        group_name = "DistanceBasedAccess"
    elif "tract" in name_lower and any(x in name_lower for x in ["kids", "seniors", "white", "black", "asian", "hispanic"]):
        parent = demo_group
        group_name = "TractDemographics"
    elif "poverty" in name_lower or "income" in name_lower or "lowi" in name_lower:
        parent = income_group
        group_name = "IncomeIndicators"
    elif "hunv" in name_lower or "snap" in name_lower or "housing" in name_lower:
        parent = housing_group
        group_name = "HousingIndicators"
    else:
        parent = food_access_iri
        group_name = "FoodAccessVariable"

    iri = store.create_class(
        label=name, definition=desc, parent_iri=parent,
        source="USDA_FARA", original_name=name,
        annotations={"spaceo_confidence": "1.0", "spaceo_approvalMethod": "automatic"},
    )
    if iri:
        # Add spatial/temporal restrictions
        axiom.add_restriction(iri, "hasSpatialResolution", "some", store.onto["CensusTract"].iri if store.onto["CensusTract"] else "")
        axiom.add_restriction(iri, "hasTemporalResolution", "some", store.onto["Annual"].iri if store.onto["Annual"] else "")
        axiom.add_restriction(iri, "derivedFrom", "some", fara_dataset)
        fara_created += 1
        log("CAPTURE", "CREATED", f"{name} → {group_name} [census_tract, annual, USDA_FARA]", indent=1)

log("CAPTURE", "OK", f"Source 1 complete: {fara_created} FARA classes created")


# ============================================================
# PHASE 2b: CAPTURE SOURCE 2 — PRISM (PDF-extracted)
# ============================================================

print("\n" + "=" * 80)
print("PHASE 2b: CAPTURE — PRISM Climate Data (PDF-extracted)")
print("=" * 80)

prism_vars = [
    {"name": "Ppt", "definition": "Daily/monthly total precipitation (rain + melted snow)", "unit": "mm"},
    {"name": "Tmax", "definition": "Daily maximum air temperature", "unit": "Cel"},
    {"name": "Tmin", "definition": "Daily minimum air temperature", "unit": "Cel"},
    {"name": "Tmean", "definition": "Daily mean air temperature, calculated as (tmax+tmin)/2", "unit": "Cel"},
    {"name": "Tdmean", "definition": "Daily mean dew point temperature", "unit": "Cel"},
    {"name": "Vpdmin", "definition": "Daily minimum vapor pressure deficit", "unit": "hPa"},
    {"name": "Vpdmax", "definition": "Daily maximum vapor pressure deficit", "unit": "hPa"},
    {"name": "Soltotal", "definition": "Total daily global shortwave solar irradiance on horizontal surface", "unit": "W.m-2"},
    {"name": "Solslope", "definition": "Total daily global shortwave solar irradiance on terrain-sloped surface", "unit": "W.m-2"},
    {"name": "Solclear", "definition": "Clear-sky global shortwave solar irradiance on horizontal surface", "unit": "W.m-2"},
    {"name": "Soltrans", "definition": "Atmospheric transmittance of global shortwave solar irradiance", "unit": "1"},
]

log("CAPTURE", "OK", f"Extracted {len(prism_vars)} PRISM variables from PDF")

# Cross-reference climate concepts
if xref:
    log("INTEGRATE", "XREF", "Cross-referencing PRISM concepts with BioPortal...")
    xref_results = {}
    for concept in ["precipitation", "air temperature", "dew point", "solar irradiance", "vapor pressure"]:
        results = xref.lookup_bioportal(concept, ontologies=["ENVO", "CHEBI", "PATO"], limit=3)
        xref_results[concept] = results
        if results:
            best = results[0]
            log("INTEGRATE", "MATCH", f"'{concept}' → {best['label']} ({best['source_ontology']}) [{best['iri'][:55]}]", indent=1)
        else:
            log("INTEGRATE", "SKIP", f"'{concept}' → no match", indent=1)

# Model PRISM hierarchy
climate_iri = store.create_class(
    label="ClimateVariable", definition="Variables measuring climate and weather conditions",
    parent_iri=nat_env_iri, source="PRISM",
)

# Sub-groups
temp_iri = store.create_class(label="TemperatureVariable", definition="Air temperature measurements", parent_iri=climate_iri, source="PRISM")
precip_iri = store.create_class(label="PrecipitationVariable", definition="Precipitation measurements", parent_iri=climate_iri, source="PRISM")
vpd_iri = store.create_class(label="VaporPressureVariable", definition="Vapor pressure deficit measurements", parent_iri=climate_iri, source="PRISM")
solar_iri = store.create_class(label="SolarRadiationVariable", definition="Solar irradiance measurements", parent_iri=climate_iri, source="PRISM")

axiom.add_disjoint([temp_iri, precip_iri, vpd_iri, solar_iri])
log("MODEL", "DISJOINT", "Temperature ⊥ Precipitation ⊥ VaporPressure ⊥ SolarRadiation")

# Add equivalence to ENVO precipitation if found
if xref and xref_results.get("precipitation"):
    envo_precip = xref_results["precipitation"][0]
    store.add_equivalence(precip_iri, envo_precip["iri"])
    log("INTEGRATE", "MATCH", f"PrecipitationVariable owl:equivalentClass {envo_precip['label']} ({envo_precip['iri'][:55]})")

# Create PRISM dataset
prism_dataset = store.create_class(label="PRISM_Dataset", definition="PRISM climate grids, 800m resolution, 1895-present", parent_iri=dataset_cls)

# Map variables to groups
group_map = {
    "Ppt": precip_iri, "Tmax": temp_iri, "Tmin": temp_iri, "Tmean": temp_iri, "Tdmean": temp_iri,
    "Vpdmin": vpd_iri, "Vpdmax": vpd_iri,
    "Soltotal": solar_iri, "Solslope": solar_iri, "Solclear": solar_iri, "Soltrans": solar_iri,
}

# Create unit classes
unit_mm = store.create_class(label="Millimeter", definition="mm — millimeters")
unit_cel = store.create_class(label="DegreeCelsius", definition="°C — degrees Celsius")
unit_hpa = store.create_class(label="Hectopascal", definition="hPa — hectopascals")
unit_wm2 = store.create_class(label="WattPerSquareMeter", definition="W/m² — watts per square meter")
unit_dimless = store.create_class(label="Dimensionless", definition="Dimensionless ratio (0-1)")

unit_map = {
    "mm": unit_mm, "Cel": unit_cel, "hPa": unit_hpa, "W.m-2": unit_wm2, "1": unit_dimless,
}

prism_created = 0
for var in prism_vars:
    parent = group_map[var["name"]]
    group_name = store.get_class(iri=parent)["label"]

    iri = store.create_class(
        label=var["name"], definition=var["definition"],
        parent_iri=parent, source="PRISM", original_name=var["name"],
        annotations={"spaceo_confidence": "0.95", "spaceo_approvalMethod": "automatic"},
    )
    if iri:
        # Add restrictions
        axiom.add_restriction(iri, "hasSpatialResolution", "some", store.onto["Grid800m"].iri if store.onto["Grid800m"] else "")
        axiom.add_restriction(iri, "hasTemporalResolution", "some", store.onto["Daily"].iri if store.onto["Daily"] else "")
        axiom.add_restriction(iri, "derivedFrom", "some", prism_dataset)

        unit_cls = unit_map.get(var["unit"])
        if unit_cls:
            axiom.add_restriction(iri, "hasUnit", "some", unit_cls)

        prism_created += 1
        log("CAPTURE", "CREATED", f"{var['name']} → {group_name} [grid_800m, daily, {var['unit']}]", indent=1)

log("CAPTURE", "OK", f"Source 2 complete: {prism_created} PRISM classes created")


# ============================================================
# PHASE 2c: CAPTURE SOURCE 3 — ACAG V5 (Air Quality, simulated)
# ============================================================

print("\n" + "=" * 80)
print("PHASE 2c: CAPTURE — ACAG V5 Air Quality Composition")
print("=" * 80)

acag_vars = [
    {"name": "PM25_Total", "definition": "Annual mean PM2.5 total mass concentration", "unit": "ug.m-3"},
    {"name": "PM25_BC", "definition": "Annual mean black carbon component of PM2.5", "unit": "ug.m-3"},
    {"name": "PM25_Sulfate", "definition": "Annual mean sulfate component of PM2.5", "unit": "ug.m-3"},
    {"name": "PM25_Nitrate", "definition": "Annual mean nitrate component of PM2.5", "unit": "ug.m-3"},
    {"name": "PM25_Ammonium", "definition": "Annual mean ammonium component of PM2.5", "unit": "ug.m-3"},
    {"name": "PM25_OrganicMatter", "definition": "Annual mean organic matter component of PM2.5", "unit": "ug.m-3"},
    {"name": "PM25_MineralDust", "definition": "Annual mean mineral dust component of PM2.5", "unit": "ug.m-3"},
    {"name": "PM25_SeaSalt", "definition": "Annual mean sea salt component of PM2.5", "unit": "ug.m-3"},
]

log("CAPTURE", "OK", f"Extracted {len(acag_vars)} ACAG V5 variables")

# Cross-reference PM2.5 and components
if xref:
    log("INTEGRATE", "XREF", "Cross-referencing ACAG concepts with BioPortal (CHEBI, ENVO)...")
    for concept in ["PM2.5", "black carbon", "sulfate", "ammonium", "nitrate"]:
        results = xref.lookup_bioportal(concept, ontologies=["CHEBI", "ENVO"], limit=3)
        if results:
            best = results[0]
            log("INTEGRATE", "MATCH", f"'{concept}' → {best['label']} ({best['source_ontology']}) [{best['iri'][:55]}]", indent=1)
        else:
            log("INTEGRATE", "SKIP", f"'{concept}' → no match", indent=1)

# Model ACAG hierarchy
aq_iri = store.create_class(
    label="AirQualityVariable", definition="Variables measuring ambient air quality composition",
    parent_iri=nat_env_iri, source="ACAG_V5",
)
pm_iri = store.create_class(
    label="ParticulateMatterVariable", definition="Fine particulate matter (PM2.5) composition variables",
    parent_iri=aq_iri, source="ACAG_V5",
)

# Declare AirQuality disjoint with Climate (both under NaturalEnvironment)
axiom.add_disjoint([climate_iri, aq_iri])
log("MODEL", "DISJOINT", "ClimateVariable ⊥ AirQualityVariable")

# Create unit class
unit_ugm3 = store.create_class(label="MicrogramPerCubicMeter", definition="μg/m³ — micrograms per cubic meter")

# Create ACAG dataset
acag_dataset = store.create_class(label="ACAG_V5_Dataset", definition="ACAG V5 global PM2.5 composition, 1km grid, 2000-2021", parent_iri=dataset_cls)

# Add PM2.5 equivalence to CHEBI if found
if xref:
    chebi_results = xref.lookup_bioportal("PM2.5", ontologies=["CHEBI"], limit=3)
    if chebi_results:
        store.add_equivalence(pm_iri, chebi_results[0]["iri"])
        log("INTEGRATE", "MATCH", f"ParticulateMatterVariable owl:equivalentClass {chebi_results[0]['label']} ({chebi_results[0]['iri'][:55]})")

acag_created = 0
for var in acag_vars:
    iri = store.create_class(
        label=var["name"], definition=var["definition"],
        parent_iri=pm_iri, source="ACAG_V5", original_name=var["name"],
        annotations={"spaceo_confidence": "0.95", "spaceo_approvalMethod": "automatic"},
    )
    if iri:
        axiom.add_restriction(iri, "hasSpatialResolution", "some", store.onto["Grid1km"].iri if store.onto["Grid1km"] else "")
        axiom.add_restriction(iri, "hasTemporalResolution", "some", store.onto["Annual"].iri if store.onto["Annual"] else "")
        axiom.add_restriction(iri, "hasUnit", "some", unit_ugm3)
        axiom.add_restriction(iri, "derivedFrom", "some", acag_dataset)
        acag_created += 1
        log("CAPTURE", "CREATED", f"{var['name']} → ParticulateMatter [grid_1km, annual, ug/m3]", indent=1)

log("CAPTURE", "OK", f"Source 3 complete: {acag_created} ACAG classes created")


# ============================================================
# PHASE 5a: EVALUATE — Validate after 3 sources
# ============================================================

print("\n" + "=" * 80)
print("PHASE 5a: EVALUATE — Validate ontology after 3 sources")
print("=" * 80)

report = query.validate_ontology()
log("EVALUATE", "OK" if not report["errors"] else "ERROR", f"{len(report['errors'])} errors, {len(report['warnings'])} warnings")
for w in report["warnings"][:5]:
    log("EVALUATE", "WARN", w, indent=1)

stats = query.get_stats()
log("EVALUATE", "OK", f"Classes: {stats['class_count']}, Depth: {stats['max_depth']}, Properties: {stats['property_count']}, Sources: {stats['sources']}")

# Test competency questions with SPARQL
log("EVALUATE", "SPARQL", "Testing competency questions...")

# CQ1: What variables are from PRISM?
cq1 = sparql.query("""
    SELECT ?var ?label WHERE {
        ?var a owl:Class .
        ?var rdfs:label ?label .
        ?var spaceo:dcterms_source "PRISM" .
    }
""")
log("EVALUATE", "SPARQL", f"CQ1: Variables from PRISM → {len(cq1)} results: {[r['label'] for r in cq1[:5]]}")

# CQ2: What variables are under AirQualityVariable?
aq_children = query.get_children(label="AirQualityVariable")
pm_children = query.get_children(label="ParticulateMatterVariable")
log("EVALUATE", "SPARQL", f"CQ2: AirQuality children → {[c['label'] for c in aq_children]}")
log("EVALUATE", "SPARQL", f"      PM2.5 components → {[c['label'] for c in pm_children]}")

# CQ3: What are the top-level domains?
tree = query.get_hierarchy()
top_labels = [n["label"] for n in tree]
log("EVALUATE", "SPARQL", f"CQ3: Top-level hierarchy → {top_labels}")

# Save snapshot for diff
with tempfile.NamedTemporaryFile(suffix=".rdf", delete=False) as f:
    snapshot_3sources = f.name
export.export_owl("rdfxml", snapshot_3sources)


# ============================================================
# PHASE 2d: EXTEND — Source 4: EPA Walkability (simulated)
# ============================================================

print("\n" + "=" * 80)
print("PHASE 2d: EXTEND — EPA Walkability Index")
print("=" * 80)

walk_vars = [
    {"name": "NatWalkInd", "definition": "National Walkability Index score (1-20)", "unit": "score"},
    {"name": "D2A_EpHHm", "definition": "Employment and household entropy diversity measure", "unit": "1"},
    {"name": "D3B", "definition": "Street intersection density per square mile", "unit": "count.mi-2"},
    {"name": "D4A", "definition": "Distance from population-weighted centroid to nearest transit stop", "unit": "m"},
    {"name": "D2B_E8MIXA", "definition": "Employment 8-tier land use diversity", "unit": "1"},
    {"name": "D1C", "definition": "Gross activity density (employment + households per acre)", "unit": "count.acre-1"},
]

log("CAPTURE", "OK", f"Extracted {len(walk_vars)} EPA Walkability variables")

if xref:
    log("INTEGRATE", "XREF", "Cross-referencing walkability concepts...")
    for concept in ["walkability", "street intersection density", "transit access"]:
        results = xref.lookup_bioportal(concept, ontologies=["ENVO", "ExO"], limit=3)
        if results:
            log("INTEGRATE", "MATCH", f"'{concept}' → {results[0]['label']} ({results[0]['source_ontology']})", indent=1)
        else:
            log("INTEGRATE", "SKIP", f"'{concept}' → no match", indent=1)

# Model Walkability hierarchy
walk_iri = store.create_class(
    label="WalkabilityVariable", definition="Variables measuring walkability and pedestrian accessibility",
    parent_iri=built_env_iri, source="EPA_SLD",
)

density_iri = store.create_class(label="LandUseDensity", definition="Land use and activity density measures", parent_iri=walk_iri, source="EPA_SLD")
diversity_iri = store.create_class(label="LandUseDiversity", definition="Land use mix and diversity measures", parent_iri=walk_iri, source="EPA_SLD")
design_iri = store.create_class(label="StreetDesign", definition="Street network design measures", parent_iri=walk_iri, source="EPA_SLD")
transit_iri = store.create_class(label="TransitAccess", definition="Distance to transit measures", parent_iri=walk_iri, source="EPA_SLD")

axiom.add_disjoint([density_iri, diversity_iri, design_iri, transit_iri])
log("MODEL", "DISJOINT", "LandUseDensity ⊥ LandUseDiversity ⊥ StreetDesign ⊥ TransitAccess")

epa_dataset = store.create_class(label="EPA_SLD_Dataset", definition="EPA Smart Location Database 2021", parent_iri=dataset_cls)

group_map_walk = {
    "NatWalkInd": walk_iri, "D1C": density_iri,
    "D2A_EpHHm": diversity_iri, "D2B_E8MIXA": diversity_iri,
    "D3B": design_iri, "D4A": transit_iri,
}

walk_created = 0
for var in walk_vars:
    parent = group_map_walk.get(var["name"], walk_iri)
    group_name = store.get_class(iri=parent)["label"]

    iri = store.create_class(
        label=var["name"], definition=var["definition"],
        parent_iri=parent, source="EPA_SLD", original_name=var["name"],
        annotations={"spaceo_confidence": "0.9", "spaceo_approvalMethod": "automatic"},
    )
    if iri:
        axiom.add_restriction(iri, "hasSpatialResolution", "some", store.onto["CensusBlockGroup"].iri if store.onto["CensusBlockGroup"] else "")
        axiom.add_restriction(iri, "derivedFrom", "some", epa_dataset)
        walk_created += 1
        log("CAPTURE", "CREATED", f"{var['name']} → {group_name} [block_group, EPA_SLD]", indent=1)

log("CAPTURE", "OK", f"Source 4 complete: {walk_created} Walkability classes created")


# ============================================================
# PHASE 5b: EVALUATE — Validate extended ontology + diff
# ============================================================

print("\n" + "=" * 80)
print("PHASE 5b: EVALUATE — Validate extended ontology")
print("=" * 80)

report = query.validate_ontology()
log("EVALUATE", "OK" if not report["errors"] else "ERROR", f"{len(report['errors'])} errors, {len(report['warnings'])} warnings")

stats = query.get_stats()
log("EVALUATE", "OK", f"Classes: {stats['class_count']}, Depth: {stats['max_depth']}, Sources: {stats['sources']}")

# Diff against 3-source snapshot
with tempfile.NamedTemporaryFile(suffix=".rdf", delete=False) as f:
    snapshot_4sources = f.name
export.export_owl("rdfxml", snapshot_4sources)

diff = merge.diff_ontologies(snapshot_3sources, snapshot_4sources)
log("EVALUATE", "OK", f"Diff: +{len(diff['added'])} added, -{len(diff['removed'])} removed, {len(diff['unchanged'])} unchanged")
log("EVALUATE", "OK", f"New classes: {sorted(diff['added'])[:8]}{'...' if len(diff['added']) > 8 else ''}")

os.unlink(snapshot_3sources)
os.unlink(snapshot_4sources)

# Full SPARQL CQ test
log("EVALUATE", "SPARQL", "Testing competency questions on extended ontology...")

# CQ: What domains exist?
domains = query.get_children(label="ExposomeVariable")
log("EVALUATE", "SPARQL", f"Domains: {[d['label'] for d in domains]}")

# CQ: What sources are represented?
log("EVALUATE", "SPARQL", f"Sources: {stats['sources']}")

# CQ: How many variables per domain?
for domain in domains:
    def count_recursive(label):
        children = query.get_children(label=label)
        total = len(children)
        for c in children:
            total += count_recursive(c["label"])
        return total
    subtree_count = count_recursive(domain["label"])
    log("EVALUATE", "SPARQL", f"  {domain['label']}: {subtree_count} classes (incl. subgroups)", indent=1)


# ============================================================
# PHASE 6: RELEASE — Export final ontology
# ============================================================

print("\n" + "=" * 80)
print("PHASE 6: RELEASE — Export and verify")
print("=" * 80)

output_dir = os.path.join(os.path.dirname(__file__), "..", "data")
os.makedirs(output_dir, exist_ok=True)

ttl_path = os.path.join(output_dir, "ontology_4sources.ttl")
export.export_owl("turtle", ttl_path)
log("RELEASE", "OK", f"Turtle: {ttl_path} ({os.path.getsize(ttl_path):,} bytes)")

catalog_path = os.path.join(output_dir, "catalog_4sources.md")
export.export_catalog("markdown", catalog_path)
log("RELEASE", "OK", f"Catalog: {catalog_path} ({os.path.getsize(catalog_path):,} bytes)")

# Verify namespace hygiene
with open(ttl_path) as f:
    content = f.read()

checks = [
    ("@prefix skos:", "@prefix skos:" in content),
    ("@prefix dcterms:", "@prefix dcterms:" in content),
    ("skos:definition used", "skos:definition" in content),
    ("dcterms:source used", "dcterms:source" in content),
    ("xsd:dateTime for dates", "xsd:dateTime" in content),
    ("owl:versionInfo present", "owl:versionInfo" in content),
    ("owl:Restriction present", "owl:Restriction" in content or "owl:someValuesFrom" in content),
    ("owl:AllDisjointClasses", "owl:AllDisjointClasses" in content or "owl:disjointWith" in content or "AllDisjoint" in content.replace(" ", "")),
]

log("RELEASE", "OK", "Namespace hygiene checks:")
all_pass = True
for check_name, passed in checks:
    status = "OK" if passed else "ERROR"
    log("RELEASE", status, f"  {check_name}", indent=1)
    if not passed:
        all_pass = False


# ============================================================
# Print final hierarchy
# ============================================================

print("\n" + "=" * 80)
print("FINAL ONTOLOGY HIERARCHY")
print("=" * 80)

def print_tree(nodes, indent=0):
    for n in nodes:
        children = n.get("children", [])
        source = ""
        cls_data = store.get_class(label=n["label"])
        if cls_data and cls_data.get("annotations", {}).get("dcterms:source"):
            source = f" [{cls_data['annotations']['dcterms:source']}]"
        child_count = f" ({len(children)})" if children else ""
        print(f"{'  ' * indent}{'├── ' if indent > 0 else ''}{n['label']}{child_count}{source}")
        if children:
            print_tree(children, indent + 1)

tree = query.get_hierarchy()
print_tree(tree)


# ============================================================
# Summary
# ============================================================

print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)

final_stats = query.get_stats()
print(f"  Total classes:    {final_stats['class_count']}")
print(f"  Max depth:        {final_stats['max_depth']}")
print(f"  Properties:       {final_stats['property_count']}")
print(f"  Sources:          {', '.join(final_stats['sources'])}")
print(f"  FARA variables:   {fara_created}")
print(f"  PRISM variables:  {prism_created}")
print(f"  ACAG variables:   {acag_created}")
print(f"  Walk variables:   {walk_created}")
print(f"  Turtle size:      {os.path.getsize(ttl_path):,} bytes")
print(f"  Catalog size:     {os.path.getsize(catalog_path):,} bytes")
print(f"  All checks pass:  {'YES' if all_pass else 'NO'}")

# Cleanup
world.close()
if os.path.exists(db_path):
    os.unlink(db_path)

print("\n" + "=" * 80)
if all_pass:
    print("INTEGRATION TEST PASSED")
else:
    print("INTEGRATION TEST FAILED — see errors above")
print("=" * 80)
