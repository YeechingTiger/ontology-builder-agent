"""Bootstrap a small ontology for testing the ontologist skill.
Creates: ExposomeVariable > NaturalEnvironmentVariable > ClimateVariable, AirQualityVariable
         + core properties + value partitions
Run from ontology-builder-mcp/ directory.
"""
import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/ontology-builder-mcp")

import owlready2
from engine.store import OntologyStore
from engine.axiom import AxiomEngine
from engine.pattern import PatternEngine

fd, db_path = tempfile.mkstemp(suffix=".sqlite3")
os.close(fd); os.unlink(db_path)
world = owlready2.World(filename=db_path)
onto = world.get_ontology("http://spacescans.org/ontology/spaceo#")
with onto: pass

store = OntologyStore(onto)
axiom = AxiomEngine(onto, store)
pattern = PatternEngine(onto, store, axiom)

# Upper hierarchy
exp = store.create_class(label="ExposomeVariable", definition="A variable measuring an aspect of the human exposome")
nat = store.create_class(label="NaturalEnvironmentVariable", definition="Natural environmental exposure variable", parent_iri=exp)
built = store.create_class(label="BuiltEnvironmentVariable", definition="Built environment variable", parent_iri=exp)
social = store.create_class(label="SocialEnvironmentVariable", definition="Social/economic environment variable", parent_iri=exp)
axiom.add_disjoint([nat, built, social])

climate = store.create_class(label="ClimateVariable", definition="Climate and weather variables", parent_iri=nat)
aq = store.create_class(label="AirQualityVariable", definition="Ambient air quality variables", parent_iri=nat)
axiom.add_disjoint([climate, aq])

# Properties
store.create_property(label="measuresQuality", domain_iri=exp, range_type="object", property_type="object")
store.create_property(label="hasUnit", domain_iri=exp, range_type="object", property_type="object")
store.create_property(label="hasSpatialResolution", domain_iri=exp, range_type="object", property_type="object")
store.create_property(label="hasTemporalResolution", domain_iri=exp, range_type="object", property_type="object")
store.create_property(label="derivedFrom", domain_iri=exp, range_type="object", property_type="object")

# Value partitions
pattern.create_value_partition("SpatialResolution", ["CensusTract", "Grid800m", "Grid1km", "Grid4km"])
pattern.create_value_partition("TemporalResolution", ["Daily", "Monthly", "Annual"])

# Dataset class
store.create_class(label="Dataset", definition="A source dataset")

print(f"Bootstrap complete: db={db_path}")
print(f"Classes: {len(list(onto.classes()))}")
