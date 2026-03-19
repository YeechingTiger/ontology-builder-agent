#!/usr/bin/env python3
"""
Full Coordinator Pipeline Test — 3 datasets, 15 variables
Demonstrates the main-agent + analyzer subagent architecture.

Sources:
  FARA:  5 food access variables (census tract, annual)
  PRISM: 5 climate variables (800m grid, daily)
  ACAG:  5 PM2.5 components (1km grid, annual)

Shows:
  - Per-variable conceptual analysis (genus-differentia)
  - BioPortal search + semantic evaluation of each result
  - Conflict detection (same concept from different sources)
  - Hierarchy design decisions
  - Sequential write execution
  - Final ontology with reasoning provenance
"""
import os, sys, json, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import owlready2
from engine.store import OntologyStore
from engine.query import QueryEngine
from engine.axiom import AxiomEngine
from engine.sparql import SparqlEngine
from engine.pattern import PatternEngine
from engine.export import ExportEngine
from engine.xref import XrefEngine

API_KEY = os.environ.get("BIOPORTAL_API_KEY", "")
OUTPUT_DIR = os.path.dirname(__file__)

# ============================================================
# Logging
# ============================================================
LOG = []
def log(role, action, detail="", indent=0):
    prefix = "  " * indent
    roles = {"COORD": "🎯", "ANALYZER": "🔬", "WRITE": "✍️", "CONFLICT": "⚡",
             "XREF": "🔍", "DECIDE": "🤔", "REJECT": "✗", "ACCEPT": "✓",
             "HIERARCHY": "🌳", "VALIDATE": "✅"}
    sym = roles.get(role, "•")
    line = f"{prefix}{sym} [{role}] {action}: {detail}"
    print(line)
    LOG.append(line)


# ============================================================
# Define the 15 test variables
# ============================================================
VARIABLES = [
    # FARA
    {"name": "lapophalf", "definition": "Population count beyond 1/2 mile from supermarket",
     "source": "USDA_FARA", "unit": "count", "spatial": "census_tract", "temporal": "annual",
     "domain_hint": "food_access"},
    {"name": "PovertyRate", "definition": "Share of tract population living below federal poverty threshold",
     "source": "USDA_FARA", "unit": "percent", "spatial": "census_tract", "temporal": "annual",
     "domain_hint": "socioeconomic"},
    {"name": "MedianFamilyIncome", "definition": "Tract median family income in dollars",
     "source": "USDA_FARA", "unit": "USD", "spatial": "census_tract", "temporal": "annual",
     "domain_hint": "socioeconomic"},
    {"name": "TractKids", "definition": "Total count of children age 0-17 in census tract",
     "source": "USDA_FARA", "unit": "count", "spatial": "census_tract", "temporal": "annual",
     "domain_hint": "demographics"},
    {"name": "HUNVFlag", "definition": "Flag for tract where >= 100 households lack vehicle and are beyond 1/2 mile from supermarket",
     "source": "USDA_FARA", "unit": "boolean", "spatial": "census_tract", "temporal": "annual",
     "domain_hint": "food_access"},
    # PRISM
    {"name": "Tmax", "definition": "Daily maximum air temperature averaged over the month",
     "source": "PRISM", "unit": "Cel", "spatial": "grid_800m", "temporal": "daily",
     "domain_hint": "climate"},
    {"name": "Tmin", "definition": "Daily minimum air temperature averaged over the month",
     "source": "PRISM", "unit": "Cel", "spatial": "grid_800m", "temporal": "daily",
     "domain_hint": "climate"},
    {"name": "Ppt", "definition": "Daily total precipitation including rain and melted snow",
     "source": "PRISM", "unit": "mm", "spatial": "grid_800m", "temporal": "daily",
     "domain_hint": "climate"},
    {"name": "Vpdmin", "definition": "Daily minimum vapor pressure deficit",
     "source": "PRISM", "unit": "hPa", "spatial": "grid_800m", "temporal": "daily",
     "domain_hint": "climate"},
    {"name": "Soltotal", "definition": "Total daily global shortwave solar irradiance on horizontal surface",
     "source": "PRISM", "unit": "W.m-2", "spatial": "grid_800m", "temporal": "daily",
     "domain_hint": "climate"},
    # ACAG
    {"name": "PM25_Total", "definition": "Annual mean total PM2.5 mass concentration",
     "source": "ACAG_V5", "unit": "ug.m-3", "spatial": "grid_1km", "temporal": "annual",
     "domain_hint": "air_quality"},
    {"name": "PM25_Sulfate", "definition": "Annual mean sulfate component of PM2.5",
     "source": "ACAG_V5", "unit": "ug.m-3", "spatial": "grid_1km", "temporal": "annual",
     "domain_hint": "air_quality"},
    {"name": "PM25_Nitrate", "definition": "Annual mean nitrate component of PM2.5",
     "source": "ACAG_V5", "unit": "ug.m-3", "spatial": "grid_1km", "temporal": "annual",
     "domain_hint": "air_quality"},
    {"name": "PM25_BC", "definition": "Annual mean black carbon component of PM2.5",
     "source": "ACAG_V5", "unit": "ug.m-3", "spatial": "grid_1km", "temporal": "annual",
     "domain_hint": "air_quality"},
    {"name": "PM25_Ammonium", "definition": "Annual mean ammonium component of PM2.5",
     "source": "ACAG_V5", "unit": "ug.m-3", "spatial": "grid_1km", "temporal": "annual",
     "domain_hint": "air_quality"},
]


# ============================================================
# ANALYZER: Process one variable (simulates subagent, read-only)
# ============================================================
def analyze_variable(var, xref):
    """Simulate the analyzer subagent for one variable.
    Returns a structured analysis recommendation — NO writes."""

    name = var["name"]
    defn = var["definition"]
    source = var["source"]
    domain = var["domain_hint"]

    log("ANALYZER", f"Analyzing: {name}", f"[{source}] {defn}", indent=1)

    # 1. Conceptual analysis (genus-differentia)
    if domain == "food_access":
        genus = "FoodAccessVariable"
        if "population" in defn.lower() and "mile" in defn.lower():
            differentia = f"measures population count at distance threshold from supermarket"
            measurement_type = "count"
        elif "flag" in defn.lower():
            differentia = "binary indicator of food access status"
            measurement_type = "flag"
        else:
            differentia = "food access measure"
            measurement_type = "measure"
    elif domain == "socioeconomic":
        genus = "SocioeconomicVariable"
        if "income" in defn.lower():
            differentia = "measures household income level"
            measurement_type = "currency"
        elif "poverty" in defn.lower():
            differentia = "measures poverty prevalence"
            measurement_type = "ratio"
        else:
            differentia = "socioeconomic indicator"
            measurement_type = "measure"
    elif domain == "demographics":
        genus = "DemographicVariable"
        differentia = "counts a demographic subgroup in a census tract"
        measurement_type = "count"
    elif domain == "climate":
        if "temperature" in defn.lower():
            genus = "TemperatureVariable"
            if "maximum" in defn.lower():
                differentia = "records daily maximum air temperature"
            elif "minimum" in defn.lower():
                differentia = "records daily minimum air temperature"
            else:
                differentia = "measures air temperature"
            measurement_type = "continuous"
        elif "precipitation" in defn.lower():
            genus = "PrecipitationVariable"
            differentia = "measures total precipitation (rain + snow)"
            measurement_type = "continuous"
        elif "vapor pressure" in defn.lower():
            genus = "HumidityVariable"
            differentia = "measures vapor pressure deficit in the atmosphere"
            measurement_type = "continuous"
        elif "solar" in defn.lower():
            genus = "SolarRadiationVariable"
            differentia = "measures shortwave solar irradiance"
            measurement_type = "continuous"
        else:
            genus = "ClimateVariable"
            differentia = "climate measurement"
            measurement_type = "continuous"
    elif domain == "air_quality":
        if "total" in name.lower() and "pm2" in name.lower():
            genus = "PM25Variable"
            differentia = "total PM2.5 mass concentration"
            measurement_type = "concentration"
        elif "pm25" in name.lower() or "PM25" in name:
            genus = "PM25ComponentVariable"
            component = name.replace("PM25_", "").lower()
            differentia = f"measures {component} fraction of PM2.5"
            measurement_type = "concentration"
        else:
            genus = "AirQualityVariable"
            differentia = "air quality measurement"
            measurement_type = "concentration"
    else:
        genus = "ExposomeVariable"
        differentia = "unknown domain"
        measurement_type = "unknown"

    log("ANALYZER", "Genus-differentia",
        f"IS-A {genus} THAT {differentia}", indent=2)

    # 2. External cross-reference (BioPortal)
    external_matches = []
    if xref:
        # Choose search terms based on the concept
        search_terms = []
        if domain == "climate":
            if "temperature" in defn.lower():
                search_terms = ["air temperature"]
            elif "precipitation" in defn.lower():
                search_terms = ["precipitation"]
            elif "vapor pressure" in defn.lower():
                search_terms = ["vapor pressure deficit"]
            elif "solar" in defn.lower():
                search_terms = ["solar irradiance"]
        elif domain == "air_quality":
            component = name.replace("PM25_", "").replace("_", " ").lower()
            if "total" in component:
                search_terms = ["PM2.5", "particulate matter"]
            else:
                search_terms = [component]
        elif domain == "food_access":
            search_terms = ["food access"]
        elif domain == "socioeconomic":
            if "poverty" in defn.lower():
                search_terms = ["poverty"]
            elif "income" in defn.lower():
                search_terms = ["income"]

        for term in search_terms[:1]:  # Limit to 1 search per variable for speed
            log("XREF", f"Searching BioPortal: '{term}'",
                f"ontologies=ENVO,CHEBI,PATO,ExO", indent=2)
            results = xref.lookup_bioportal(term, ontologies=["ENVO", "CHEBI", "PATO", "ExO"], limit=5)

            for r in results[:3]:
                label = r.get("label", "")
                definition = r.get("definition", "")
                iri = r.get("iri", "")
                onto = r.get("source_ontology", "")

                # Semantic evaluation (agent reasoning)
                decision = "reject"
                reasoning = ""

                # Check: is the candidate the same kind of thing or too broad?
                if label.lower() == term.lower():
                    # Exact label match — but is it the same TYPE of thing?
                    if "process" in definition.lower() or "quality" in definition.lower():
                        decision = "measuresQuality"
                        reasoning = f"External defines the PHENOMENON/QUALITY. Our variable MEASURES it."
                    elif "obsolete" in label.lower():
                        decision = "reject"
                        reasoning = "Deprecated term — skip"
                    else:
                        decision = "closeMatch"
                        reasoning = f"Same label but different concept type (ours is a measurement variable)"
                elif len(label.split()) < len(term.split()) * 0.5:
                    decision = "reject"
                    reasoning = f"'{label}' is too broad/general for '{term}'"
                elif any(w in label.lower() for w in term.lower().split()):
                    # Partial keyword overlap
                    if "soil" in definition.lower() and domain != "soil":
                        decision = "reject"
                        reasoning = f"Wrong domain — '{label}' is about soil, not {domain}"
                    else:
                        decision = "closeMatch"
                        reasoning = f"Partial match — related concept but not identical"
                else:
                    decision = "reject"
                    reasoning = f"No meaningful semantic overlap between '{label}' and '{term}'"

                status = "ACCEPT" if decision != "reject" else "REJECT"
                log(status, f"  {label} ({onto})",
                    f"→ {decision}: {reasoning}", indent=2)

                external_matches.append({
                    "candidate_label": label,
                    "candidate_iri": iri,
                    "candidate_ontology": onto,
                    "candidate_definition": definition[:100],
                    "decision": decision,
                    "reasoning": reasoning,
                })

    # 3. Build the analysis result
    # Determine parent hierarchy
    domain_to_parent = {
        "food_access": ("SocialEnvironmentVariable", "FoodAccessVariable"),
        "socioeconomic": ("SocialEnvironmentVariable", "SocioeconomicVariable"),
        "demographics": ("SocialEnvironmentVariable", "DemographicVariable"),
        "climate": ("NaturalEnvironmentVariable", "ClimateVariable"),
        "air_quality": ("NaturalEnvironmentVariable", "AirQualityVariable"),
    }
    grandparent, parent_domain = domain_to_parent.get(domain, ("ExposomeVariable", "ExposomeVariable"))

    analysis = {
        "variable_name": name,
        "source": source,
        "conceptual_analysis": {
            "phenomenon": defn,
            "measurement_type": measurement_type,
            "genus": genus,
            "differentia": differentia,
            "proposed_label": name,
            "definition": f"A {genus} that {differentia} ({source})",
        },
        "hierarchy_placement": {
            "proposed_parent": genus,
            "parent_domain": parent_domain,
            "grandparent": grandparent,
        },
        "external_alignment": external_matches,
        "proposed_restrictions": {
            "unit": var["unit"],
            "spatial": var["spatial"],
            "temporal": var["temporal"],
            "source": source,
        },
    }

    log("ANALYZER", "Analysis complete",
        f"→ {genus} under {parent_domain}", indent=2)
    return analysis


# ============================================================
# COORDINATOR: Process all analyses and write
# ============================================================
def run_coordinator_pipeline():
    print("=" * 80)
    print("  COORDINATOR PIPELINE: 3 datasets, 15 variables")
    print("  Architecture: parallel analysis → conflict resolution → sequential write")
    print("=" * 80)

    # Setup
    fd, db_path = tempfile.mkstemp(suffix=".sqlite3")
    os.close(fd); os.unlink(db_path)
    world = owlready2.World(filename=db_path)
    onto = world.get_ontology("http://spacescans.org/ontology/spaceo#")
    with onto: pass

    store = OntologyStore(onto)
    query = QueryEngine(onto, store)
    axiom = AxiomEngine(onto, store)
    sparql = SparqlEngine(onto)
    pattern = PatternEngine(onto, store, axiom)
    export = ExportEngine(onto, store)

    xref = XrefEngine(
        bioportal_api_key=API_KEY,
        cache_db_path=os.path.join(OUTPUT_DIR, "coordinator_cache.sqlite3"),
    ) if API_KEY else None

    provenance = []

    # ============================================================
    # PHASE 1: SCOPE
    # ============================================================
    print("\n" + "=" * 80)
    log("COORD", "PHASE 1: SCOPE", "Setting up ontology structure")
    print("=" * 80)

    log("COORD", "Competency Questions", "")
    cqs = [
        "CQ1: What variables measure air quality?",
        "CQ2: What variables are from PRISM at 800m resolution?",
        "CQ3: What chemical components make up PM2.5?",
        "CQ4: What food access variables exist at census tract level?",
    ]
    for cq in cqs:
        log("COORD", "CQ", cq, indent=1)

    # Create upper structure
    exp_iri = store.create_class(label="ExposomeVariable", definition="A variable measuring an aspect of the human exposome")
    nat_iri = store.create_class(label="NaturalEnvironmentVariable", definition="Natural environmental exposure variable", parent_iri=exp_iri)
    social_iri = store.create_class(label="SocialEnvironmentVariable", definition="Social and economic environment variable", parent_iri=exp_iri)
    axiom.add_disjoint([nat_iri, social_iri])

    # Properties
    for prop in ["measuresQuality", "hasUnit", "hasSpatialResolution", "hasTemporalResolution", "derivedFrom"]:
        store.create_property(label=prop, domain_iri=exp_iri, range_type="object", property_type="object")

    # Value partitions
    pattern.create_value_partition("SpatialResolution", ["CensusTract", "Grid800m", "Grid1km"])
    pattern.create_value_partition("TemporalResolution", ["Daily", "Annual"])

    # Unit classes
    for unit_name, unit_def in [
        ("Count", "Integer count"), ("Percent", "Percentage 0-100"),
        ("USD", "US dollars"), ("Boolean", "True/false flag"),
        ("DegreesCelsius", "°C"), ("Millimeter", "mm"),
        ("Hectopascal", "hPa"), ("WattPerSquareMeter", "W/m²"),
        ("MicrogramPerCubicMeter", "μg/m³"),
    ]:
        store.create_class(label=unit_name, definition=unit_def)

    # Dataset classes
    dataset_iri = store.create_class(label="Dataset", definition="A source dataset")
    for ds_name, ds_def in [
        ("USDA_FARA_Dataset", "USDA Food Access Research Atlas 2019"),
        ("PRISM_Dataset", "PRISM climate grids, 800m, 1895-present"),
        ("ACAG_V5_Dataset", "ACAG V5 PM2.5 composition, 1km, 2000-2021"),
    ]:
        store.create_class(label=ds_name, definition=ds_def, parent_iri=dataset_iri)

    log("COORD", "Scope complete", f"{query.get_stats()['class_count']} classes created")

    # ============================================================
    # PHASE 2: CAPTURE (parallel analysis → sequential write)
    # ============================================================
    print("\n" + "=" * 80)
    log("COORD", "PHASE 2: CAPTURE", f"Analyzing {len(VARIABLES)} variables from 3 sources")
    print("=" * 80)

    # --- Step 1: Dispatch analyzers (simulated parallel) ---
    log("COORD", "Step 1", "Dispatching analyzers for all 15 variables...")
    analyses = []
    for var in VARIABLES:
        analysis = analyze_variable(var, xref)
        analyses.append(analysis)
        print()

    # --- Step 2: Collect and group by proposed parent ---
    print("\n" + "─" * 60)
    log("COORD", "Step 2", "Grouping analyses by proposed parent class")

    parent_groups = {}
    for a in analyses:
        parent = a["hierarchy_placement"]["proposed_parent"]
        parent_groups.setdefault(parent, []).append(a)

    for parent, members in parent_groups.items():
        log("HIERARCHY", f"{parent}", f"← {len(members)} variables: {[m['variable_name'] for m in members]}", indent=1)

    # --- Step 3: Detect conflicts ---
    print("\n" + "─" * 60)
    log("COORD", "Step 3", "Detecting conflicts and overlaps")

    # Check for same concept from different sources
    concept_map = {}
    for a in analyses:
        genus = a["conceptual_analysis"]["genus"]
        diff = a["conceptual_analysis"]["differentia"]
        key = (genus, diff)
        concept_map.setdefault(key, []).append(a)

    conflicts = []
    for key, group in concept_map.items():
        if len(group) > 1:
            sources = [g["source"] for g in group]
            if len(set(sources)) > 1:
                conflicts.append(group)
                names = [g["variable_name"] for g in group]
                log("CONFLICT", "Same concept, different sources",
                    f"{names} from {sources} — genus='{key[0]}', differentia='{key[1]}'")

    if not conflicts:
        log("COORD", "No cross-source conflicts", "All 15 variables are distinct concepts")

    # --- Step 4: Design hierarchy ---
    print("\n" + "─" * 60)
    log("COORD", "Step 4", "Designing concept-centric hierarchy")

    # Determine intermediate classes needed
    intermediates = {}
    for a in analyses:
        parent = a["hierarchy_placement"]["proposed_parent"]
        domain_parent = a["hierarchy_placement"]["parent_domain"]
        grandparent = a["hierarchy_placement"]["grandparent"]

        if parent not in intermediates:
            intermediates[parent] = {
                "domain_parent": domain_parent,
                "grandparent": grandparent,
                "count": 0,
            }
        intermediates[parent]["count"] += 1

    log("HIERARCHY", "Planned structure", "")
    print()
    print("    ExposomeVariable")
    print("      NaturalEnvironmentVariable")
    for name, info in intermediates.items():
        if info["grandparent"] == "NaturalEnvironmentVariable":
            domain = info["domain_parent"]
            if domain not in [i["domain_parent"] for n, i in intermediates.items() if n != name and i["grandparent"] == info["grandparent"]]:
                print(f"        {domain}")
            print(f"          {name} ({info['count']} vars)")
    print("      SocialEnvironmentVariable")
    for name, info in intermediates.items():
        if info["grandparent"] == "SocialEnvironmentVariable":
            domain = info["domain_parent"]
            print(f"        {name} ({info['count']} vars)")

    # --- Step 5: Execute writes SEQUENTIALLY ---
    print("\n" + "─" * 60)
    log("COORD", "Step 5", "Executing writes sequentially against MCP server")

    # Create domain classes first
    domain_iris = {}
    for domain_name, domain_def, parent in [
        ("ClimateVariable", "Climate and weather measurement variables", nat_iri),
        ("AirQualityVariable", "Ambient air quality measurement variables", nat_iri),
        ("FoodAccessVariable", "Food access measurement variables", social_iri),
        ("SocioeconomicVariable", "Socioeconomic indicator variables", social_iri),
        ("DemographicVariable", "Demographic count variables", social_iri),
    ]:
        iri = store.create_class(label=domain_name, definition=domain_def, parent_iri=parent)
        if iri:
            domain_iris[domain_name] = iri
            log("WRITE", f"Created domain: {domain_name}", f"⊑ {store.get_class(iri=parent)['label']}", indent=1)

    axiom.add_disjoint([domain_iris["ClimateVariable"], domain_iris["AirQualityVariable"]])
    axiom.add_disjoint([domain_iris["FoodAccessVariable"], domain_iris["SocioeconomicVariable"], domain_iris["DemographicVariable"]])
    log("WRITE", "Added disjointness", "Climate ⊥ AirQuality; FoodAccess ⊥ Socioeconomic ⊥ Demographic", indent=1)

    # Create intermediate group classes
    group_iris = {}
    for group_name, group_def, parent_name in [
        ("TemperatureVariable", "Air temperature measurements", "ClimateVariable"),
        ("PrecipitationVariable", "Precipitation measurements", "ClimateVariable"),
        ("HumidityVariable", "Atmospheric moisture/VPD measurements", "ClimateVariable"),
        ("SolarRadiationVariable", "Solar irradiance measurements", "ClimateVariable"),
        ("PM25Variable", "PM2.5 total concentration", "AirQualityVariable"),
        ("PM25ComponentVariable", "PM2.5 chemical component measurements", "AirQualityVariable"),
    ]:
        parent_iri = domain_iris.get(parent_name)
        if parent_iri:
            iri = store.create_class(label=group_name, definition=group_def, parent_iri=parent_iri)
            if iri:
                group_iris[group_name] = iri
                log("WRITE", f"Created group: {group_name}", f"⊑ {parent_name}", indent=1)

    # Add disjointness within climate
    climate_groups = [group_iris[g] for g in ["TemperatureVariable", "PrecipitationVariable", "HumidityVariable", "SolarRadiationVariable"] if g in group_iris]
    if len(climate_groups) > 1:
        axiom.add_disjoint(climate_groups)
        log("WRITE", "Disjoint", "Temperature ⊥ Precipitation ⊥ Humidity ⊥ Solar", indent=1)

    # Unit mapping
    unit_map = {"count": "Count", "percent": "Percent", "USD": "USD", "boolean": "Boolean",
                "Cel": "DegreesCelsius", "mm": "Millimeter", "hPa": "Hectopascal",
                "W.m-2": "WattPerSquareMeter", "ug.m-3": "MicrogramPerCubicMeter"}
    spatial_map = {"census_tract": "CensusTract", "grid_800m": "Grid800m", "grid_1km": "Grid1km"}
    temporal_map = {"daily": "Daily", "annual": "Annual"}
    dataset_map = {"USDA_FARA": "USDA_FARA_Dataset", "PRISM": "PRISM_Dataset", "ACAG_V5": "ACAG_V5_Dataset"}

    # Create leaf variables
    print()
    created_iris = {}
    for a in analyses:
        name = a["variable_name"]
        genus = a["conceptual_analysis"]["genus"]
        source = a["source"]

        # Find parent IRI
        parent_iri = group_iris.get(genus) or domain_iris.get(genus)
        if not parent_iri:
            # Fallback: use domain parent
            dp = a["hierarchy_placement"]["parent_domain"]
            parent_iri = domain_iris.get(dp, social_iri)

        parent_label = store.get_class(iri=parent_iri)["label"] if store.get_class(iri=parent_iri) else "?"

        iri = store.create_class(
            label=name, definition=a["conceptual_analysis"]["definition"],
            parent_iri=parent_iri, source=source, original_name=name,
            annotations={"spaceo_confidence": "0.95", "spaceo_approvalMethod": "automatic"},
        )

        if iri:
            created_iris[name] = iri

            # Add restrictions
            r = a["proposed_restrictions"]
            unit_cls = unit_map.get(r["unit"], "")
            spatial_cls = spatial_map.get(r["spatial"], "")
            temporal_cls = temporal_map.get(r["temporal"], "")
            dataset_cls = dataset_map.get(r["source"], "")

            restrictions_added = []
            if unit_cls and store.onto[unit_cls]:
                axiom.add_restriction(iri, "hasUnit", "some", store.onto[unit_cls].iri)
                restrictions_added.append(f"hasUnit some {unit_cls}")
            if spatial_cls and store.onto[spatial_cls]:
                axiom.add_restriction(iri, "hasSpatialResolution", "some", store.onto[spatial_cls].iri)
                restrictions_added.append(f"hasSpatialRes some {spatial_cls}")
            if temporal_cls and store.onto[temporal_cls]:
                axiom.add_restriction(iri, "hasTemporalResolution", "some", store.onto[temporal_cls].iri)
                restrictions_added.append(f"hasTempRes some {temporal_cls}")
            if dataset_cls and store.onto[dataset_cls]:
                axiom.add_restriction(iri, "derivedFrom", "some", store.onto[dataset_cls].iri)
                restrictions_added.append(f"derivedFrom some {dataset_cls}")

            # Add external alignment from analysis
            for ext in a["external_alignment"]:
                if ext["decision"] == "measuresQuality":
                    # Create quality stub
                    q_label = ext["candidate_label"].replace(" ", "") + "Quality"
                    q_iri = store.create_class(label=q_label, definition=f"Quality: {ext['candidate_label']}")
                    if q_iri:
                        axiom.add_restriction(iri, "measuresQuality", "some", q_iri)
                        restrictions_added.append(f"measuresQuality some {q_label}")

            log("WRITE", f"Created: {name}",
                f"⊑ {parent_label} [{source}] + {len(restrictions_added)} restrictions", indent=1)

            provenance.append({
                "variable": name, "source": source, "parent": parent_label,
                "genus": genus, "differentia": a["conceptual_analysis"]["differentia"],
                "restrictions": restrictions_added,
                "external": [e for e in a["external_alignment"] if e["decision"] != "reject"],
            })

    # PM2.5 component disjointness
    pm_components = [created_iris[n] for n in ["PM25_Sulfate", "PM25_Nitrate", "PM25_BC", "PM25_Ammonium"] if n in created_iris]
    if len(pm_components) > 1:
        axiom.add_disjoint(pm_components)
        log("WRITE", "Disjoint", "PM25_Sulfate ⊥ PM25_Nitrate ⊥ PM25_BC ⊥ PM25_Ammonium", indent=1)

    # ============================================================
    # PHASE 5: EVALUATE
    # ============================================================
    print("\n" + "=" * 80)
    log("COORD", "PHASE 5: EVALUATE", "Validating the ontology")
    print("=" * 80)

    report = query.validate_ontology()
    log("VALIDATE", "Structure", f"{len(report['errors'])} errors, {len(report['warnings'])} warnings")

    stats = query.get_stats()
    log("VALIDATE", "Stats", f"{stats['class_count']} classes, depth {stats['max_depth']}, sources: {stats['sources']}")

    # Test CQs with SPARQL
    log("VALIDATE", "Testing competency questions via SPARQL", "")

    # CQ1: What variables measure air quality?
    cq1_results = sparql.query(f"""
        SELECT ?var ?label WHERE {{
            ?var rdfs:subClassOf* <{domain_iris['AirQualityVariable']}> .
            ?var rdfs:label ?label .
            FILTER(?var != <{domain_iris['AirQualityVariable']}>)
        }}
    """)
    cq1_labels = sorted([r["label"] for r in cq1_results])
    log("VALIDATE", "CQ1: Air quality variables",
        f"{len(cq1_labels)} found: {cq1_labels}", indent=1)

    # CQ3: PM2.5 components
    pm25_parent = group_iris.get("PM25ComponentVariable", "")
    if pm25_parent:
        cq3_results = query.get_children(iri=pm25_parent)
        cq3_labels = [c["label"] for c in cq3_results]
        log("VALIDATE", "CQ3: PM2.5 components",
            f"{len(cq3_labels)} found: {cq3_labels}", indent=1)

    # CQ4: Food access at census tract
    cq4_results = sparql.query(f"""
        SELECT ?var ?label WHERE {{
            ?var rdfs:subClassOf* <{domain_iris['FoodAccessVariable']}> .
            ?var rdfs:label ?label .
            FILTER(?var != <{domain_iris['FoodAccessVariable']}>)
        }}
    """)
    cq4_labels = sorted([r["label"] for r in cq4_results])
    log("VALIDATE", "CQ4: Food access variables",
        f"{len(cq4_labels)} found: {cq4_labels}", indent=1)

    # ============================================================
    # PHASE 6: RELEASE
    # ============================================================
    print("\n" + "=" * 80)
    log("COORD", "PHASE 6: RELEASE", "Exporting ontology")
    print("=" * 80)

    ttl_path = os.path.join(OUTPUT_DIR, "coordinator_ontology.ttl")
    export.export_owl("turtle", ttl_path)
    log("COORD", "Turtle export", f"{ttl_path} ({os.path.getsize(ttl_path):,} bytes)")

    catalog_path = os.path.join(OUTPUT_DIR, "coordinator_catalog.md")
    export.export_catalog("markdown", catalog_path)
    log("COORD", "Catalog export", f"{catalog_path} ({os.path.getsize(catalog_path):,} bytes)")

    # ============================================================
    # FINAL HIERARCHY
    # ============================================================
    print("\n" + "=" * 80)
    print("  FINAL ONTOLOGY HIERARCHY")
    print("=" * 80)

    def print_tree(nodes, indent=0):
        for n in nodes:
            children = n.get("children", [])
            cls = store.get_class(label=n["label"])
            source = ""
            if cls and cls.get("annotations", {}).get("dcterms:source"):
                source = f" [{cls['annotations']['dcterms:source']}]"
            count = f" ({len(children)})" if children else ""
            print(f"{'  ' * indent}{'└── ' if indent > 0 else ''}{n['label']}{count}{source}")
            print_tree(children, indent + 1)

    tree = query.get_hierarchy()
    # Filter to main hierarchy (exclude standalone enums/units)
    main_tree = [n for n in tree if n["label"] in ["ExposomeVariable"]]
    other = [n for n in tree if n["label"] not in ["ExposomeVariable"] and n.get("children")]
    print_tree(main_tree)
    if other:
        print("\n  (Standalone classes: units, resolutions, datasets)")
        for n in other:
            print(f"  {n['label']} ({len(n.get('children', []))})")

    # ============================================================
    # PROVENANCE
    # ============================================================
    print("\n" + "=" * 80)
    print("  PROVENANCE TRACE (per-variable reasoning)")
    print("=" * 80)

    for p in provenance:
        print(f"\n  {p['variable']} [{p['source']}]")
        print(f"    Genus: {p['genus']}")
        print(f"    Differentia: {p['differentia']}")
        print(f"    Parent: {p['parent']}")
        print(f"    Restrictions: {', '.join(p['restrictions'][:3])}{'...' if len(p['restrictions']) > 3 else ''}")
        if p['external']:
            for e in p['external']:
                print(f"    External: {e['candidate_label']} ({e['candidate_ontology']}) → {e['decision']}")

    # ============================================================
    # SUMMARY
    # ============================================================
    print("\n" + "=" * 80)
    print("  SUMMARY")
    print("=" * 80)
    print(f"  Variables processed:  {len(analyses)}")
    print(f"  Classes created:      {stats['class_count']}")
    print(f"  Max depth:            {stats['max_depth']}")
    print(f"  Sources:              {', '.join(stats['sources'])}")
    print(f"  Conflicts found:      {len(conflicts)}")
    print(f"  CQ1 (air quality):    {len(cq1_labels)} vars")
    print(f"  CQ3 (PM2.5 comps):   {len(cq3_labels)} vars")
    print(f"  CQ4 (food access):    {len(cq4_labels)} vars")
    print(f"  Turtle size:          {os.path.getsize(ttl_path):,} bytes")

    # Cleanup
    world.close()
    if os.path.exists(db_path):
        os.unlink(db_path)

    # Save full log
    log_path = os.path.join(OUTPUT_DIR, "coordinator_reasoning_trace.txt")
    with open(log_path, "w") as f:
        f.write("\n".join(LOG))
    print(f"\n  Reasoning trace saved: {log_path}")

    print("\n" + "=" * 80)
    print("  PIPELINE COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    run_coordinator_pipeline()
