# Orchestrator — Exposome Full Pipeline

## Purpose
Coordinate the full exposome ontology-building pipeline from raw data dictionaries to a validated, exported OWL ontology. Calls the core workflow skills (scope → capture → model → integrate → evaluate → release) with exposome-specific configuration.

## When to Use
- User says "build the exposome ontology", "run the full pipeline"
- User provides one or more data dictionaries and wants end-to-end processing
- User wants to rebuild or extend the ontology from scratch

## Pipeline

### Phase 1: Scope (if starting fresh)
If the ontology is empty or user requests scoping:
- Load domain.yaml for namespace, target ontologies, naming conventions
- Create top-level categories from domain.yaml.top_level_categories
- Use the **scope** skill for competency questions and skeleton

### Phase 2: Ingest
For each data dictionary provided:
1. Call **ingest-dictionary** skill to extract variable records
2. Call **normalize-variables** skill to standardize records
3. Present extraction summary: N variables, confidence distribution, flagged items

### Phase 3: Build
Use **build-hierarchy** skill to:
1. Group variables by category
2. Batch create classes with `import_batch` or `create_class`
3. Add properties, restrictions, and disjointness

### Phase 4: Cross-Reference
Use the **integrate** skill to:
1. Add owl:imports for target ontologies from domain.yaml
2. Cross-reference key classes against ENVO, CHEBI, EFO
3. Establish owl:equivalentClass links for strong matches

### Phase 5: Validate
Use the **evaluate** skill to:
1. Run structural validation
2. Run HermiT reasoner
3. Test competency questions via SPARQL
4. Report quality metrics

### Phase 6: Export
Use the **release** skill to:
1. Export Turtle file
2. Generate Markdown catalog
3. Produce release notes

### Error Handling
- If ingest confidence < 0.5 on any variable: pause and ask user
- If reasoner finds inconsistency: identify problematic axioms, suggest fixes, pause
- If external API (BioPortal/OLS) is unavailable: skip cross-referencing, warn user
- After each phase: report summary, ask user to confirm before proceeding

### Progress Tracking
After each phase, report:
- Phase name completed
- Classes added/modified
- Current total class count
- Any warnings or issues

## Reference
- Domain config: `.claude/skills/exposome/domain.yaml`
- Core skills: scope, capture, model, integrate, evaluate, release
- Exposome skills: ingest-dictionary, normalize-variables, build-hierarchy
