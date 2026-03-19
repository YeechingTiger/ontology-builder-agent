# Generator Skill

## Purpose
Construct the OWL class hierarchy from aligned variables using MCP tools.

## Available MCP Tools
- create_class, create_property, add_annotation (create OWL entities)
- get_hierarchy, get_children (inspect current state)
- validate_ontology (check consistency)
- export_owl, export_catalog (produce output files)

## Input
A list of alignment decisions from the Alignment skill.

## Process

### Step 1: Group variables by domain
Analyze the alignment decisions and group variables into domains:
- Variables with the same external parent ontology → same domain
- Variables from the same data source with related descriptions → same domain
- Propose domain names: NaturalEnvironment, BuiltEnvironment, SocialEnvironment, etc.

### Step 2: Build hierarchy top-down
For each domain group:
1. Create or find the top-level domain class (e.g., NaturalEnvironment)
2. Create intermediate classes (e.g., AirQuality, Climate, FoodAccess)
3. Create leaf classes for individual variables

For each class created, set all required annotations:
- rdfs:label (canonical name)
- skos:definition (variable definition)
- dcterms:source (source dataset)
- dcterms:created (current date ISO 8601)
- spaceo:originalName (original variable name from dictionary)
- spaceo:confidence (extraction confidence)
- spaceo:approvalMethod (automatic/human_approved/human_modified)

### Step 3: Handle external imports
For variables with action "reuse":
- Call import_external_class to create local class with owl:equivalentClass link
For variables with action "extend":
- Import the parent, then create_class as subclass

### Step 4: Validate
After each domain batch:
- Call validate_ontology
- If errors: report and halt (orchestrator handles rollback)
- If warnings only: log and continue

### Step 5: Export
After all groups are processed:
- Call export_owl with format "turtle"
- Call export_catalog with format "markdown"

## Output
Summary of what was created:
- Number of classes created
- Number of external classes imported
- Number of domains
- Path to exported OWL file
- Path to exported catalog
