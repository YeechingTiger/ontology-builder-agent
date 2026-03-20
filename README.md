# Ontology Builder Agent

An AI agent that builds OWL ontologies through collaborative human-AI workflow. The human provides domain knowledge; the agent provides ontology engineering discipline.

**Funded by:** NIH NIEHS R24ES036131 (SPACESCANS)

## How It Works

```
Human (domain expert)          Agent (ontology engineer)         MCP Server (OWL engine)

"Build an exposome         ->  Checks design decisions       ->  16 tools for CRUD,
 data catalog ontology"        Ingests data sources              query, validate, export
                               Designs hierarchy
"These are my data         ->  Evaluates BioPortal matches       owlready2 + SQLite
 sources and variables"        Adds restrictions per CQs          BioPortal API
                               Validates + exports                HermiT reasoner
```

The agent follows a **file-based pipeline** where every concept goes through YAML files on disk before reaching the ontology. Every decision is logged with reasoning for full auditability.

## Architecture

| Layer | Purpose | Files |
|-------|---------|-------|
| **Skill** | Agent behavior — orchestrator + sub-agents | `.claude/skills/ontology-agent/` |
| **References** | Cited knowledge — design choices, alignment guide, 9 modeling patterns | `.claude/skills/ontology-agent/references/` |
| **MCP Server** | 16 OWL tools exposed via Model Context Protocol | `ontology-builder-mcp/server.py` |
| **Engine** | OWL operations — store, query, axiom, export, reasoner, SPARQL | `ontology-builder-mcp/engine/` |
| **Workspace** | Pipeline state — concepts.yaml, decisions.yaml, status.yaml | `workspace/` |

### Pipeline Stages

```
SCOPE -> INGEST -> SCAFFOLD -> REFINE -> MODEL -> VALIDATE -> EMIT
  |        |          |          |         |         |          |
  Ask 5    Extract    Design     BioPortal  Add      Check      Export
  design   concepts   hierarchy  evaluate   restric- structure  OWL +
  choices  from any   + human    per        tions    + SPARQL   catalog
           source     approval   concept    per CQs  CQ test
```

### 16 MCP Tools

| Category | Tools |
|----------|-------|
| **READ** | `get_hierarchy`, `get_class`, `search_classes` |
| **EXTERNAL** | `lookup_bioportal` |
| **BUILD** | `create_class`, `create_property`, `add_annotation`, `add_restriction`, `add_disjoint`, `update_class`, `remove_class` |
| **VALIDATE** | `validate_ontology`, `sparql_query`, `run_reasoner` |
| **EXPORT** | `export_owl`, `export_catalog` |

### Sub-Agent Templates

| Agent | Role | Tools Used |
|-------|------|------------|
| Ingester (4 variants) | Extract concepts from data dict / OWL / conversation / document | Read, Glob, Grep |
| Grouper | Design hierarchy scaffold with genus-differentia | MCP read tools |
| Evaluator | BioPortal lookup + placement confirmation per subtree | MCP read + lookup_bioportal |
| Validator | Structural checks, CQ testing, reasoner | validate, sparql, reasoner |

### Knowledge Engineering

The agent's ontology knowledge is **codified, cited, and testable** — not just "what Claude knows":

| Reference Doc | Content | Sources |
|---------------|---------|---------|
| `design-choices.md` | 5 fundamental design decisions | Ontology engineering practice |
| `external-alignment.md` | How to evaluate BioPortal matches | OBO Foundry practices |
| `modeling-patterns.md` | 9 CQ-to-OWL pattern mappings | W3C OEP, OBO Academy, Noy & McGuinness 2001 |

## Quick Start

### Prerequisites

- Python 3.9+
- Java runtime (for HermiT reasoner, optional)
- [Claude Code](https://claude.com/claude-code) CLI

### Setup

```bash
cd ontology-builder-mcp
pip install -e ".[dev]"
```

### Configure MCP Server

Add to `.claude/settings.local.json`:

```json
{
  "mcpServers": {
    "ontology-builder": {
      "command": "python3",
      "args": ["server.py"],
      "cwd": "<path>/ontology-builder-mcp"
    }
  }
}
```

### Run

In Claude Code, the ontology-agent skill triggers automatically when you ask to build an ontology:

```
> Build an ontology for clinical trial data — phases, endpoints, interventions
```

The agent will:
1. Check for `design-decisions.md` (gate)
2. Ask 5 design questions if missing
3. Ingest your data sources
4. Design and present hierarchy for approval
5. Build with restrictions per competency questions
6. Validate and export

## Use Cases

See `docs/use-cases/` for worked examples.

## Testing

```bash
cd ontology-builder-mcp
python3 -m pytest tests/ -x -q
```

Skill-level TDD tests are in `ontologist-workspace/skill-tests/`.

## Project Structure

```
.claude/skills/ontology-agent/     # Agent skill (orchestrator + sub-agents)
  SKILL.md                         # State machine, gate, file protocol
  agents/                          # 7 sub-agent prompt templates
  references/                      # 3 cited reference docs

ontology-builder-mcp/              # MCP server + engine
  server.py                        # 16 tools
  engine/                          # 8 modules (~1,300 lines)
  patterns/                        # 4 YAML design pattern templates
  tests/                           # 94 tests

workspace/                         # Pipeline state (created at runtime)
  concepts.yaml                    # Intermediate representation
  decisions.yaml                   # Provenance log
  status.yaml                      # Resumability
  staging/                         # Sub-agent output

docs/
  ontology-agent-overview.md       # Design overview
  superpowers/specs/               # Design spec
  archived/                        # Historical docs
```

## License

MIT

## Citation

If you use this tool in your research, please cite:

> SPACESCANS: Semantics Standards and Tools for Spatial and Contextual Exposome Data.
> NIH NIEHS R24ES036131. PIs: Jiang Bian (Indiana University), Cui Tao (Mayo Clinic), Hui Hu (Harvard University).
