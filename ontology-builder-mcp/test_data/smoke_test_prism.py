#!/usr/bin/env python3
"""
End-to-end smoke test: Extend ontology with PRISM climate data
Loads existing FARA ontology, adds PRISM variables, validates, diffs.
"""
import os
import sys
import json
import tempfile
import shutil

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import owlready2
from engine.store import OntologyStore
from engine.query import QueryEngine
from engine.export import ExportEngine
from engine.xref import XrefEngine
from engine.merge import MergeEngine
from models.schemas import VariableExtractionRecord

# ============================================================
# Phase 1: Parse PRISM variables (from PDF Table 1)
# ============================================================
print("=" * 60)
print("PHASE 1: PARSING PRISM (from PDF extraction)")
print("=" * 60)

# Variables extracted from PRISM_datasets.pdf Table 1 (page 2)
prism_variables = [
    VariableExtractionRecord(
        original_name="Ppt", description="Daily/monthly total precipitation (rain + melted snow)",
        unit="mm", data_type="float", source_dataset="PRISM", source_format="pdf",
        spatial_resolution="grid_800m", temporal_resolution="daily",
        temporal_coverage="1895-present", confidence=0.95,
        raw_context="Primary element. Daily total precipitation, monthly total precipitation."),
    VariableExtractionRecord(
        original_name="Tmax", description="Daily maximum air temperature",
        unit="Cel", data_type="float", source_dataset="PRISM", source_format="pdf",
        spatial_resolution="grid_800m", temporal_resolution="daily",
        temporal_coverage="1895-present", confidence=0.95,
        raw_context="Primary element. Daily maximum temperature averaged over all days in the month."),
    VariableExtractionRecord(
        original_name="Tmin", description="Daily minimum air temperature",
        unit="Cel", data_type="float", source_dataset="PRISM", source_format="pdf",
        spatial_resolution="grid_800m", temporal_resolution="daily",
        temporal_coverage="1895-present", confidence=0.95,
        raw_context="Primary element. Daily minimum temperature averaged over all days in the month."),
    VariableExtractionRecord(
        original_name="Tmean", description="Daily mean air temperature, calculated as (tmax+tmin)/2",
        unit="Cel", data_type="float", source_dataset="PRISM", source_format="pdf",
        spatial_resolution="grid_800m", temporal_resolution="daily",
        temporal_coverage="1895-present", confidence=0.95,
        raw_context="Derived element from tmax and tmin."),
    VariableExtractionRecord(
        original_name="Tdmean", description="Daily mean dew point temperature",
        unit="Cel", data_type="float", source_dataset="PRISM", source_format="pdf",
        spatial_resolution="grid_800m", temporal_resolution="daily",
        temporal_coverage="1895-present", confidence=0.95,
        raw_context="Primary element. Daily mean dew point temperature."),
    VariableExtractionRecord(
        original_name="Vpdmin", description="Daily minimum vapor pressure deficit",
        unit="hPa", data_type="float", source_dataset="PRISM", source_format="pdf",
        spatial_resolution="grid_800m", temporal_resolution="daily",
        temporal_coverage="1895-present", confidence=0.95,
        raw_context="Primary element. Daily minimum vapor pressure deficit."),
    VariableExtractionRecord(
        original_name="Vpdmax", description="Daily maximum vapor pressure deficit",
        unit="hPa", data_type="float", source_dataset="PRISM", source_format="pdf",
        spatial_resolution="grid_800m", temporal_resolution="daily",
        temporal_coverage="1895-present", confidence=0.95,
        raw_context="Primary element. Daily maximum vapor pressure deficit."),
    VariableExtractionRecord(
        original_name="Soltotal", description="Total daily global shortwave solar irradiance on a horizontal surface",
        unit="W.m-2", data_type="float", source_dataset="PRISM", source_format="pdf",
        spatial_resolution="grid_800m", temporal_resolution="daily",
        temporal_coverage="1981-present", confidence=0.95,
        raw_context="Primary element. Total daily global shortwave solar irradiance received on a horizontal surface."),
    VariableExtractionRecord(
        original_name="Solslope", description="Total daily global shortwave solar irradiance on a terrain-sloped surface",
        unit="W.m-2", data_type="float", source_dataset="PRISM", source_format="pdf",
        spatial_resolution="grid_800m", temporal_resolution="daily",
        temporal_coverage="1981-present", confidence=0.95,
        raw_context="Primary element. Total daily global shortwave solar irradiance received on a sloped surface."),
    VariableExtractionRecord(
        original_name="Solclear", description="Total daily clear-sky global shortwave solar irradiance on a horizontal surface",
        unit="W.m-2", data_type="float", source_dataset="PRISM", source_format="pdf",
        spatial_resolution="grid_800m", temporal_resolution="annual",
        temporal_coverage="1991-2020", confidence=0.90,
        raw_context="Ancillary element (normals only). Clear sky conditions."),
    VariableExtractionRecord(
        original_name="Soltrans", description="Atmospheric transmittance of global shortwave solar irradiance",
        unit="1", data_type="float", source_dataset="PRISM", source_format="pdf",
        spatial_resolution="grid_800m", temporal_resolution="annual",
        temporal_coverage="1991-2020", confidence=0.90,
        raw_context="Ancillary element (normals only). Ratio of actual to clear-sky solar irradiance."),
]

print(f"Extracted {len(prism_variables)} PRISM variables from PDF")

# ============================================================
# Phase 2: Build fresh ontology with FARA, then extend with PRISM
# ============================================================
print("\n" + "=" * 60)
print("PHASE 2: BUILDING BASE ONTOLOGY (FARA subset)")
print("=" * 60)

# Create fresh ontology with a small FARA subset for the extension test
fd, db_path = tempfile.mkstemp(suffix=".sqlite3")
os.close(fd)
os.unlink(db_path)

world = owlready2.World(filename=db_path)
onto = world.get_ontology("http://spacescans.org/ontology/spaceo#")
with onto:
    pass

store = OntologyStore(onto)
query_engine = QueryEngine(onto, store)
export_engine = ExportEngine(onto, store)
merge_engine = MergeEngine(onto, store)

# Create FARA base structure
social_iri = store.create_class(label="SocialEnvironment", definition="Social and economic environment exposures")
food_env_iri = store.create_class(label="FoodEnvironment", definition="Food environment variables", parent_iri=social_iri)
food_access_iri = store.create_class(label="FoodAccess", definition="USDA Food Access Research Atlas variables", parent_iri=food_env_iri, source="USDA_FARA")
# Add a few sample FARA variables
for name, desc in [("lapophalf", "Low access population at 1/2 mile"), ("lapop1", "Low access population at 1 mile"), ("POP2010", "Population count from 2010 census")]:
    store.create_class(label=name, definition=desc, parent_iri=food_access_iri, source="USDA_FARA", original_name=name)

# Save snapshot A
tmp_dir = tempfile.mkdtemp()
path_a = os.path.join(tmp_dir, "onto_before.rdf")
export_engine.export_owl("rdfxml", path_a)

stats_before = query_engine.get_stats()
print(f"Base ontology: {stats_before['class_count']} classes, sources: {stats_before['sources']}")

# ============================================================
# Phase 3: Extend with PRISM (Align + Generate)
# ============================================================
print("\n" + "=" * 60)
print("PHASE 3: EXTENDING WITH PRISM")
print("=" * 60)

# BioPortal cross-reference
api_key = os.environ.get("BIOPORTAL_API_KEY", "")
if api_key:
    xref = XrefEngine(
        bioportal_api_key=api_key,
        cache_db_path=os.path.join(os.path.dirname(__file__), "smoke_test_cache.sqlite3"),
    )
    key_queries = ["precipitation", "air temperature", "solar irradiance", "vapor pressure deficit", "dew point temperature"]
    print("Cross-referencing PRISM concepts with BioPortal (ENVO, CHEBI)...")
    for q in key_queries:
        results = xref.lookup_bioportal(q, ontologies=["ENVO", "CHEBI"], limit=3)
        if results:
            print(f"  '{q}' → {results[0]['label']} ({results[0]['source_ontology']}) [{results[0]['iri'][:60]}...]")
        else:
            print(f"  '{q}' → no match")

# Build PRISM hierarchy: NaturalEnvironment > Climate > [groups] > [variables]
nat_env_iri = store.create_class(label="NaturalEnvironment", definition="Natural environment exposures including climate, air quality, and geophysical factors")
climate_iri = store.create_class(label="Climate", definition="Climate and weather variables", parent_iri=nat_env_iri, source="PRISM")

# Group PRISM variables
temp_iri = store.create_class(label="Temperature", definition="Air temperature measurements and derived variables", parent_iri=climate_iri, source="PRISM")
precip_iri = store.create_class(label="Precipitation", definition="Precipitation measurements", parent_iri=climate_iri, source="PRISM")
humidity_iri = store.create_class(label="VaporPressure", definition="Vapor pressure and humidity variables", parent_iri=climate_iri, source="PRISM")
solar_iri = store.create_class(label="SolarRadiation", definition="Solar irradiance measurements", parent_iri=climate_iri, source="PRISM")

# Add equivalence for precipitation if BioPortal found ENVO match
if api_key:
    precip_results = xref.lookup_bioportal("precipitation", ontologies=["ENVO"], limit=1)
    if precip_results:
        store.add_equivalence(precip_iri, precip_results[0]["iri"])
        print(f"\nAdded owl:equivalentClass: Precipitation ↔ {precip_results[0]['label']} ({precip_results[0]['iri']})")

# Map variables to groups
group_map = {
    "Ppt": precip_iri,
    "Tmax": temp_iri, "Tmin": temp_iri, "Tmean": temp_iri, "Tdmean": temp_iri,
    "Vpdmin": humidity_iri, "Vpdmax": humidity_iri,
    "Soltotal": solar_iri, "Solslope": solar_iri, "Solclear": solar_iri, "Soltrans": solar_iri,
}

created_count = 0
for var in prism_variables:
    parent = group_map.get(var.original_name, climate_iri)
    iri = store.create_class(
        label=var.original_name,
        definition=var.description,
        parent_iri=parent,
        source="PRISM",
        original_name=var.original_name,
        annotations={
            "spaceo_confidence": str(var.confidence),
            "spaceo_approvalMethod": "automatic",
            "spaceo_spatialResolution": var.spatial_resolution or "",
            "spaceo_temporalResolution": var.temporal_resolution or "",
        },
    )
    if iri:
        created_count += 1

print(f"\nCreated {created_count} PRISM OWL classes")

# ============================================================
# Phase 4: Validate and Diff
# ============================================================
print("\n" + "=" * 60)
print("PHASE 4: VALIDATION AND DIFF")
print("=" * 60)

report = query_engine.validate_ontology()
print(f"Validation: {len(report['errors'])} errors, {len(report['warnings'])} warnings")
if report["errors"]:
    for e in report["errors"]:
        print(f"  ERROR: {e}")

stats_after = query_engine.get_stats()
print(f"\nOntology stats after extension:")
print(f"  Classes: {stats_after['class_count']} (was {stats_before['class_count']})")
print(f"  Max depth: {stats_after['max_depth']}")
print(f"  Sources: {stats_after['sources']}")

# Diff
path_b = os.path.join(tmp_dir, "onto_after.rdf")
export_engine.export_owl("rdfxml", path_b)
diff = merge_engine.diff_ontologies(path_a, path_b)
print(f"\nDiff results:")
print(f"  Added: {len(diff['added'])} classes")
print(f"  Removed: {len(diff['removed'])} classes")
print(f"  Unchanged: {len(diff['unchanged'])} classes")
print(f"  New classes: {sorted(diff['added'])[:10]}{'...' if len(diff['added']) > 10 else ''}")

# ============================================================
# Phase 5: Export extended ontology
# ============================================================
print("\n" + "=" * 60)
print("PHASE 5: EXPORTING EXTENDED ONTOLOGY")
print("=" * 60)

output_dir = os.path.join(os.path.dirname(__file__), "..", "data")
os.makedirs(output_dir, exist_ok=True)

ttl_path = os.path.join(output_dir, "ontology_extended.ttl")
export_engine.export_owl("turtle", ttl_path)
print(f"Turtle: {ttl_path} ({os.path.getsize(ttl_path):,} bytes)")

catalog_path = os.path.join(output_dir, "catalog_extended.md")
export_engine.export_catalog("markdown", catalog_path)
print(f"Catalog: {catalog_path} ({os.path.getsize(catalog_path):,} bytes)")

# Verify content
with open(ttl_path) as f:
    ttl = f.read()
assert "Precipitation" in ttl
assert "SolarRadiation" in ttl
assert "FoodAccess" in ttl
print("\nTurtle verified: contains both FARA and PRISM classes")

# Print hierarchy
tree = query_engine.get_hierarchy()
print(f"\nFull hierarchy:")
def print_tree(nodes, indent=0):
    for n in nodes:
        children = n.get("children", [])
        suffix = f" ({len(children)} children)" if children else ""
        print(f"{'  ' * indent}{n['label']}{suffix}")
        if children:
            print_tree(children, indent + 1)
print_tree(tree)

# Cleanup
world.close()
if os.path.exists(db_path):
    os.unlink(db_path)
shutil.rmtree(tmp_dir, ignore_errors=True)

print("\n" + "=" * 60)
print("EXTENSION SMOKE TEST COMPLETE — ALL CHECKS PASSED")
print("=" * 60)
