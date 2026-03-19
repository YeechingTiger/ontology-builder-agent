#!/usr/bin/env python3
"""
Add 'daily maximum air temperature' to the ontology.

Task: Add the concept 'daily maximum air temperature'. It's from PRISM,
measured at 800m grid resolution, daily temporal resolution, in degrees Celsius.

The ontology already has:
  - ExposomeVariable > NaturalEnvironmentVariable > ClimateVariable, AirQualityVariable
  - Properties: measuresQuality, hasUnit, hasSpatialResolution, hasTemporalResolution, derivedFrom
  - Value partitions for SpatialResolution (Grid800m, ...) and TemporalResolution (Daily, ...)
  - A Dataset class

This script:
1. Bootstraps the base ontology structure (as specified)
2. Adds DailyMaximumAirTemperature as a child of ClimateVariable
3. Adds supporting classes (TemperatureVariable intermediate, DegreesCelsius unit, PRISMDataset)
4. Connects the class with OWL restrictions
5. Validates the result
6. Writes output to output.txt
"""

import sys
import os
import tempfile
from datetime import datetime, timezone

# Add the MCP engine to path
sys.path.insert(0, '/Users/xinghe/Desktop/ontology-builder-agent/ontology-builder-mcp')

import owlready2
from owlready2 import Thing, ObjectProperty, AnnotationProperty, AllDisjoint

OUTPUT_LINES = []

def out(msg=""):
    OUTPUT_LINES.append(msg)
    print(msg)


# ─────────────────────────────────────────────────────────────────────────────
# Step 1: Bootstrap base ontology structure
# ─────────────────────────────────────────────────────────────────────────────

out("=" * 70)
out("Adding 'daily maximum air temperature' to the ontology")
out("=" * 70)
out()
out(f"Timestamp: {datetime.now().isoformat()}")
out()

BASE_IRI = "http://spacescans.org/ontology/spaceo#"
world = owlready2.World()
onto = world.get_ontology(BASE_IRI)

out("Step 1: Bootstrapping base ontology structure")
out("-" * 50)

with onto:
    # Annotation properties
    class skos_definition(AnnotationProperty): namespace = onto
    class skos_altLabel(AnnotationProperty): namespace = onto
    class dcterms_source(AnnotationProperty): namespace = onto
    class dcterms_created(AnnotationProperty): namespace = onto
    class spaceo_originalName(AnnotationProperty): namespace = onto
    class spaceo_confidence(AnnotationProperty): namespace = onto
    class spaceo_approvalMethod(AnnotationProperty): namespace = onto

    # Object properties
    class measuresQuality(ObjectProperty): namespace = onto
    class hasUnit(ObjectProperty): namespace = onto
    class hasSpatialResolution(ObjectProperty): namespace = onto
    class hasTemporalResolution(ObjectProperty): namespace = onto
    class derivedFrom(ObjectProperty): namespace = onto

    # Upper hierarchy: ExposomeVariable > NaturalEnvironmentVariable > ClimateVariable, AirQualityVariable
    class ExposomeVariable(Thing): namespace = onto
    ExposomeVariable.label = ["ExposomeVariable"]
    ExposomeVariable.skos_definition = ["A variable measuring an aspect of the human exposome"]

    class NaturalEnvironmentVariable(ExposomeVariable): namespace = onto
    NaturalEnvironmentVariable.label = ["NaturalEnvironmentVariable"]
    NaturalEnvironmentVariable.skos_definition = ["Natural environmental exposure variable"]

    class BuiltEnvironmentVariable(ExposomeVariable): namespace = onto
    BuiltEnvironmentVariable.label = ["BuiltEnvironmentVariable"]

    class SocialEnvironmentVariable(ExposomeVariable): namespace = onto
    SocialEnvironmentVariable.label = ["SocialEnvironmentVariable"]

    AllDisjoint([NaturalEnvironmentVariable, BuiltEnvironmentVariable, SocialEnvironmentVariable])

    class ClimateVariable(NaturalEnvironmentVariable): namespace = onto
    ClimateVariable.label = ["ClimateVariable"]
    ClimateVariable.skos_definition = ["Climate and weather variables"]

    class AirQualityVariable(NaturalEnvironmentVariable): namespace = onto
    AirQualityVariable.label = ["AirQualityVariable"]
    AirQualityVariable.skos_definition = ["Ambient air quality variables"]

    AllDisjoint([ClimateVariable, AirQualityVariable])

    # SpatialResolution value partition
    class SpatialResolution(Thing): namespace = onto
    SpatialResolution.label = ["SpatialResolution"]
    SpatialResolution.skos_definition = ["Value partition: CensusTract, Grid800m, Grid1km, Grid4km"]

    class CensusTract(SpatialResolution): namespace = onto
    CensusTract.label = ["CensusTract"]

    class Grid800m(SpatialResolution): namespace = onto
    Grid800m.label = ["Grid800m"]
    Grid800m.skos_definition = ["800-meter grid cell spatial resolution"]

    class Grid1km(SpatialResolution): namespace = onto
    Grid1km.label = ["Grid1km"]

    class Grid4km(SpatialResolution): namespace = onto
    Grid4km.label = ["Grid4km"]

    # TemporalResolution value partition
    class TemporalResolution(Thing): namespace = onto
    TemporalResolution.label = ["TemporalResolution"]
    TemporalResolution.skos_definition = ["Value partition: Daily, Monthly, Annual"]

    class Daily(TemporalResolution): namespace = onto
    Daily.label = ["Daily"]
    Daily.skos_definition = ["Daily temporal resolution — one value per calendar day"]

    class Monthly(TemporalResolution): namespace = onto
    Monthly.label = ["Monthly"]

    class Annual(TemporalResolution): namespace = onto
    Annual.label = ["Annual"]

    # Dataset class
    class Dataset(Thing): namespace = onto
    Dataset.label = ["Dataset"]
    Dataset.skos_definition = ["A source dataset"]

out("  Created: ExposomeVariable > NaturalEnvironmentVariable > ClimateVariable, AirQualityVariable")
out("  Created: SpatialResolution partition: CensusTract, Grid800m, Grid1km, Grid4km")
out("  Created: TemporalResolution partition: Daily, Monthly, Annual")
out("  Created: Dataset class")
out("  Created: Properties: measuresQuality, hasUnit, hasSpatialResolution, hasTemporalResolution, derivedFrom")
out()


# ─────────────────────────────────────────────────────────────────────────────
# Step 2: Add supporting classes needed for the temperature concept
# ─────────────────────────────────────────────────────────────────────────────

out("Step 2: Adding supporting classes for temperature concept")
out("-" * 50)

NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

with onto:
    # Intermediate group class: TemperatureVariable under ClimateVariable
    # This groups all temperature measurements (Tmax, Tmin, Tmean) together
    class TemperatureVariable(ClimateVariable): namespace = onto
    TemperatureVariable.label = ["TemperatureVariable"]
    TemperatureVariable.skos_definition = [
        "A climate variable that measures the temperature of ambient air at a given location and time."
    ]
    TemperatureVariable.dcterms_created = [NOW]

    out("  Created: TemperatureVariable (child of ClimateVariable)")
    out("    Rationale: Groups all temperature measurements (Tmax, Tmin, Tmean)")

    # Unit: DegreesCelsius
    class TemperatureUnit(Thing): namespace = onto
    TemperatureUnit.label = ["TemperatureUnit"]

    class DegreesCelsius(TemperatureUnit): namespace = onto
    DegreesCelsius.label = ["DegreesCelsius"]
    DegreesCelsius.skos_definition = ["Degrees Celsius (°C) — standard SI-derived unit for temperature"]
    DegreesCelsius.dcterms_created = [NOW]

    out("  Created: DegreesCelsius (unit for temperature measurements)")

    # Dataset: PRISM
    class PRISMDataset(Dataset): namespace = onto
    PRISMDataset.label = ["PRISMDataset"]
    PRISMDataset.skos_definition = [
        "The PRISM (Parameter-elevation Regressions on Independent Slopes Model) climate dataset. "
        "Produced by Oregon State University. Provides gridded climate data at 800m resolution "
        "across the contiguous USA."
    ]
    PRISMDataset.dcterms_source = ["https://prism.oregonstate.edu/"]
    PRISMDataset.dcterms_created = [NOW]

    out("  Created: PRISMDataset (child of Dataset, source=https://prism.oregonstate.edu/)")

    # Quality stub: AirTemperatureQuality
    # This represents the phenomenon being measured (air temperature as a quality/phenomenon).
    # Cross-referenced to ENVO:air_temperature (http://purl.obolibrary.org/obo/ENVO_01001581)
    class AirTemperatureQuality(Thing): namespace = onto
    AirTemperatureQuality.label = ["AirTemperatureQuality"]
    AirTemperatureQuality.skos_definition = [
        "The quality of ambient air temperature — the thermal state of the air at a location. "
        "Cross-referenced to ENVO:air_temperature (http://purl.obolibrary.org/obo/ENVO_01001581)."
    ]
    AirTemperatureQuality.dcterms_created = [NOW]

    out("  Created: AirTemperatureQuality (quality/phenomenon being measured)")
    out("    Cross-referenced to ENVO:air_temperature (http://purl.obolibrary.org/obo/ENVO_01001581)")

out()


# ─────────────────────────────────────────────────────────────────────────────
# Step 3: Create DailyMaximumAirTemperature
# ─────────────────────────────────────────────────────────────────────────────

out("Step 3: Creating DailyMaximumAirTemperature")
out("-" * 50)

with onto:
    class DailyMaximumAirTemperature(TemperatureVariable): namespace = onto
    DailyMaximumAirTemperature.label = ["DailyMaximumAirTemperature"]
    DailyMaximumAirTemperature.skos_definition = [
        "A climate measurement variable recording the maximum ambient air temperature "
        "observed within a calendar day at a given grid location, derived from the PRISM "
        "gridded climate dataset at 800-meter spatial resolution. Reported in degrees Celsius."
    ]
    DailyMaximumAirTemperature.skos_altLabel = [
        "Tmax", "daily Tmax", "maximum daily temperature", "daily maximum temperature"
    ]
    DailyMaximumAirTemperature.dcterms_source = ["https://prism.oregonstate.edu/"]
    DailyMaximumAirTemperature.dcterms_created = [NOW]
    DailyMaximumAirTemperature.spaceo_originalName = ["tmax"]
    DailyMaximumAirTemperature.spaceo_confidence = ["0.95"]
    DailyMaximumAirTemperature.spaceo_approvalMethod = ["manual"]

out("  Created: DailyMaximumAirTemperature")
out("  Hierarchy: ExposomeVariable > NaturalEnvironmentVariable > ClimateVariable > TemperatureVariable > DailyMaximumAirTemperature")
out()


# ─────────────────────────────────────────────────────────────────────────────
# Step 4: Add OWL restrictions
# ─────────────────────────────────────────────────────────────────────────────

out("Step 4: Adding OWL restrictions to DailyMaximumAirTemperature")
out("-" * 50)

with onto:
    # 1. measuresQuality: the phenomenon being measured
    DailyMaximumAirTemperature.is_a.append(measuresQuality.some(AirTemperatureQuality))
    out("  + measuresQuality some AirTemperatureQuality")

    # 2. hasUnit: degrees Celsius
    DailyMaximumAirTemperature.is_a.append(hasUnit.some(DegreesCelsius))
    out("  + hasUnit some DegreesCelsius")

    # 3. hasSpatialResolution: 800m grid (PRISM)
    DailyMaximumAirTemperature.is_a.append(hasSpatialResolution.some(Grid800m))
    out("  + hasSpatialResolution some Grid800m")

    # 4. hasTemporalResolution: daily
    DailyMaximumAirTemperature.is_a.append(hasTemporalResolution.some(Daily))
    out("  + hasTemporalResolution some Daily")

    # 5. derivedFrom: PRISM dataset
    DailyMaximumAirTemperature.is_a.append(derivedFrom.some(PRISMDataset))
    out("  + derivedFrom some PRISMDataset")

out()


# ─────────────────────────────────────────────────────────────────────────────
# Step 5: Validate and report
# ─────────────────────────────────────────────────────────────────────────────

out("Step 5: Validation")
out("-" * 50)

cls = onto["DailyMaximumAirTemperature"]
assert cls is not None, "DailyMaximumAirTemperature not found in ontology!"

checks = {
    "rdfs:label":           bool(cls.label),
    "skos:definition":      bool(cls.skos_definition),
    "dcterms:created":      bool(cls.dcterms_created),
    "dcterms:source":       bool(cls.dcterms_source),
    "spaceo:originalName":  bool(cls.spaceo_originalName),
    "skos:altLabel":        bool(cls.skos_altLabel),
    "OWL restrictions (5)": len([a for a in cls.is_a if not isinstance(a, type)]) >= 5,
}

all_pass = True
for name, result in checks.items():
    status = "PASS" if result else "FAIL"
    if not result:
        all_pass = False
    out(f"  [{status}] {name}")

out()
out(f"  Validation result: {'ALL CHECKS PASSED' if all_pass else 'SOME CHECKS FAILED'}")
out()


# ─────────────────────────────────────────────────────────────────────────────
# Step 6: Final summary
# ─────────────────────────────────────────────────────────────────────────────

out("=" * 70)
out("SUMMARY")
out("=" * 70)
out()
out("CONCEPT ADDED: DailyMaximumAirTemperature")
out()
out("HIERARCHY:")
out("  ExposomeVariable")
out("  └─ NaturalEnvironmentVariable")
out("     └─ ClimateVariable")
out("        └─ TemperatureVariable           [NEW — intermediate group]")
out("           └─ DailyMaximumAirTemperature [NEW — leaf concept]")
out()
out("ANNOTATIONS:")
out(f"  rdfs:label           = \"{cls.label[0]}\"")
out(f"  skos:definition      = \"{cls.skos_definition[0]}\"")
out(f"  skos:altLabel        = {list(cls.skos_altLabel)}")
out(f"  dcterms:source       = \"{cls.dcterms_source[0]}\"")
out(f"  dcterms:created      = \"{cls.dcterms_created[0]}\"")
out(f"  spaceo:originalName  = \"{cls.spaceo_originalName[0]}\"")
out(f"  spaceo:confidence    = \"{cls.spaceo_confidence[0]}\"")
out(f"  spaceo:approvalMethod= \"{cls.spaceo_approvalMethod[0]}\"")
out()
out("OWL RESTRICTIONS:")
for axiom in cls.is_a:
    if not isinstance(axiom, type):
        out(f"  {axiom}")
out()
out("TOTAL CLASSES IN ONTOLOGY:")
all_classes = list(onto.classes())
out(f"  {len(all_classes)} classes")
out()
out("Ontology IRI: " + BASE_IRI)
out()


# ─────────────────────────────────────────────────────────────────────────────
# Write output
# ─────────────────────────────────────────────────────────────────────────────

output_path = "/Users/xinghe/Desktop/ontology-builder-agent/ontologist-workspace/iteration-1/test-1-add-temperature/without_skill/output.txt"
os.makedirs(os.path.dirname(output_path), exist_ok=True)

with open(output_path, "w") as f:
    f.write("\n".join(OUTPUT_LINES))
    f.write("\n")

print(f"\n[DONE] Output written to: {output_path}")
print(f"[DONE] Total output lines: {len(OUTPUT_LINES)}")
