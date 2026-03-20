# Ontology Builder Agent — Architecture

> **Current overview:** See [ontology-agent-overview.md](ontology-agent-overview.md) for the full design.
> **Design spec:** See [superpowers/specs/2026-03-19-ontology-agent-design.md](superpowers/specs/2026-03-19-ontology-agent-design.md) for implementation details.

## System Layers

```
.claude/skills/ontology-agent/           ← Agent skill (orchestrator + sub-agents)
  SKILL.md                               ← State machine, gate, file protocol
  agents/                                ← 7 sub-agent prompt templates
  references/                            ← 3 reference docs (design-choices, external-alignment, modeling-patterns)

ontology-builder-mcp/                    ← MCP server + engine
  server.py                              ← 16 tools exposed via MCP
  engine/                                ← OWL operations (owlready2 + SQLite)
  patterns/                              ← 4 YAML design pattern templates
  tests/                                 ← 94 tests
```

## 16 MCP Tools

| Category | Tools |
|----------|-------|
| **READ** | `get_hierarchy`, `get_class`, `search_classes` |
| **EXTERNAL** | `lookup_bioportal` |
| **BUILD** | `create_class`, `create_property`, `add_annotation`, `add_restriction`, `add_disjoint`, `update_class`, `remove_class` |
| **VALIDATE** | `validate_ontology`, `sparql_query`, `run_reasoner` |
| **EXPORT** | `export_owl`, `export_catalog` |

## Engine Modules (Not Exposed as Tools)

Additional engine capabilities exist but are not exposed through MCP tools. They are tested and available for future use:

| Module | Functions | Purpose |
|--------|-----------|---------|
| `pattern.py` | `apply_pattern`, `create_value_partition` | Design pattern instantiation |
| `merge.py` | `propose_merge`, `execute_merge`, `diff_ontologies`, `import_batch` | Duplicate handling, batch import |
| `query.py` | `find_similar`, `get_stats` | Fuzzy search, statistics |
| `xref.py` | `lookup_ols`, `get_external_class` | OLS4 lookups, external class details |
| `axiom.py` | `add_import` | owl:imports management |
