# Comprehensive Test Cases for Ontology Agent

## Test Matrix

### By Input Type
- T1: Single concept from conversation
- T2: Batch from data dictionary (15 variables)
- T3: From existing OWL file
- T4: Multi-source merge (2 datasets with overlap)

### By Modeling Pattern
- T5: Purpose B — needs restrictions (queryable catalog)
- T6: Value partition — closed value set
- T7: Part-whole — compositional hierarchy
- T8: Quality/measurement distinction

### By Workflow
- T9: Fresh start — no design-decisions.md
- T10: Extend existing ontology with new domain
- T11: Restructure — fix sibling level violations

### Edge Cases
- T12: Ambiguous BioPortal match — agent must reason about specificity
- T13: Cross-domain concept — fits under multiple parents
