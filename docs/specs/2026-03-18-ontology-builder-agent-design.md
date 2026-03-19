# Ontology Builder Agent — Design Spec

## Problem

Exposome research draws data from diverse sources (environmental monitoring, biomonitoring, health records, geospatial, surveys) across multiple institutes. Each source ships its own data dictionary in varying formats — Excel tabs, PDF codebooks, NetCDF metadata, web pages, REST endpoints, journal papers. There is no unified catalog or standard for exposome variables, making cross-study harmonization painful and error-prone.

## Goal

Build a Claude Code-powered agent that ingests heterogeneous data dictionaries, extracts and normalizes variable definitions using a bottom-up approach, cross-references existing biomedical ontologies, and produces a formal OWL/RDF ontology with a unified data catalog.

## Requirements

- **Bottom-up approach**: data dictionaries drive the ontology structure — no imposed top-down schema
- **Dual mode**: build an ontology from scratch given a set of data dictionaries, or extend an existing ontology (e.g., SPACEO) when new dictionaries arrive
- **Cross-reference**: reuse classes from established ontologies (ExO, ENVO, CHEBI, HHEAR) following ontology engineering best practices
- **Configurable autonomy**: fully automatic, semi-interactive (pause at grouping/hierarchy decisions), or per-variable manual approval
- **Output format**: OWL/RDF (formal ontology), interoperable with BioPortal and OLS
- **Architecture**: Claude Code skills for reasoning-heavy work + MCP server for stateful ontology operations
- **Diverse input formats**: CSV, Excel, PDF, NetCDF metadata, FGDC XML, ArcGIS REST endpoints, web pages

## Error Handling

**External API failures (BioPortal, OLS4):**
- Retry with exponential backoff (3 attempts, 1s/2s/4s)
- If all retries fail: log warning and skip cross-referencing for the current variable. The Alignment skill proceeds with local ontology search only. A `xref_skipped` flag is recorded in provenance.
- In semi-interactive/manual mode: notify the user that external cross-referencing is unavailable

**Parse failures:**
- If a parser extracts 0 variables: the orchestrator halts for that source with an error message, does not skip silently. The user can retry with a different parser or provide a manual extraction.
- If individual variable extraction confidence is below 0.5: the variable is rejected (not included in output). Between 0.5-0.8: flagged for human review regardless of autonomy mode. Above 0.8: accepted.
- For deterministic parsers (`parse-tabular`, `parse-netcdf-meta`): confidence is always 1.0 for successfully parsed fields, 0.0 for missing/malformed fields.

**Validation failures:**
- If `validate_ontology` reports errors after a batch: the Generator rolls back the entire batch by reloading from the last saved owlready2 checkpoint (owlready2 does not expose native transaction rollback — the MCP server saves a checkpoint before each batch and reloads it on failure). The Alignment skill is re-invoked for the failed batch with the errors as context.
- Warnings (e.g., orphan classes) are logged but do not block.

**MCP tool errors:**
- All MCP tools return a structured response: `{success: bool, data: ..., error: {code: string, message: string}}`.
- Error codes: `NOT_FOUND`, `DUPLICATE`, `VALIDATION_ERROR`, `EXTERNAL_API_ERROR`, `PERSISTENCE_ERROR`.

**PDF parsing limitations:**
- V1 assumes text-extractable PDFs only. Scanned PDFs (no text layer) are out of scope.
- If `parse-pdf` detects no extractable text, it returns an error rather than producing garbage.

## Architecture

```
+-----------------------------------------------------------+
|                   Claude Code Agent                        |
|                                                            |
|  +-----------+ +-----------+ +-----------+ +------------+  |
|  | Parser    | |Normalizer | | Alignment | | Generator  |  |
|  | Skills    | | Skill     | | Skill     | | Skill      |  |
|  +-----+-----+ +-----+-----+ +-----+-----+ +-----+------+  |
|        |              |              |              |         |
|  +-----+--------------+--------------+--------------+-----+  |
|  |               Orchestrator Skill                       |  |
|  |    (workflow, autonomy modes, provenance, prompts)     |  |
|  +----------------------------+---------------------------+  |
+-------------------------------|------------------------------+
                                | MCP protocol
+-------------------------------|------------------------------+
|            Ontology MCP Server (Python)                      |
|                               |                              |
|  +--------+ +--------+ +-----+----+ +---------+ +--------+  |
|  | Store  | | Query  | | External | | Merge & | | Export |  |
|  | (CRUD) | | Engine | | Xref     | | Diff    | | & Cat  |  |
|  +---+----+ +---+----+ +----+-----+ +----+----+ +---+----+  |
|      |          |            |             |          |       |
|  +---+----------+-----+ +---+-------+ +---+----------+---+  |
|  | owlready2 + rdflib | | BioPortal | | Turtle/RDF/XML   |  |
|  | (OWL engine)        | | OLS4 APIs | | serialization    |  |
|  +----------+----------+ +-----------+ +------------------+  |
|             |                                                |
|  +----------+----------+                                     |
|  | ontology.owl (file) |                                     |
|  +---------------------+                                     |
+--------------------------------------------------------------+
```

Top layer (Skills): all reasoning — understanding variable meanings, deciding hierarchy placement, resolving ambiguity, interacting with the human.

Bottom layer (MCP Server): all state — CRUD on OWL classes, query/search, external ontology lookups, serialization. No reasoning, just reliable atomic operations.

## Skills Design

### Orchestrator Skill

Top-level entry point managing two workflows:

**Workflow A — Build from scratch:**
1. Accept list of data dictionary files/URLs
2. For each dictionary: Parse -> Normalize -> Align -> Generate
3. After all sources: validate full ontology, export

**Workflow B — Extend existing ontology:**
1. Load existing ontology into MCP server
2. Accept new data dictionary
3. Parse -> Normalize -> Align against existing + external -> Merge/Extend
4. Validate, export updated ontology

**Autonomy modes** (set at start of run):

| Mode | Behavior |
|---|---|
| `automatic` | Agent processes all variables end-to-end, human reviews final output |
| `semi-interactive` | Agent pauses at grouping/hierarchy decisions and ambiguous mappings, proceeds automatically on clear matches |
| `manual` | Agent pauses after every variable for human approval |

The orchestrator tracks provenance for every class: source dictionary, original variable name, extraction date, approval method (agent or human), and cross-reference matches found.

**Autonomy mode mechanics:** "Pause" means the agent presents a structured decision prompt in the Claude Code terminal — showing the proposed action, alternatives considered, and supporting evidence (e.g., BioPortal matches found) — then awaits user response via standard interactive input. In `automatic` mode, the agent logs all decisions to a provenance file (`provenance.jsonl`) for post-hoc human review.

### Parser Skills

A family of skills, one per format type. Each takes a raw source and outputs a Variable Extraction Record.

| Skill | Input | Strategy |
|---|---|---|
| `parse-tabular` | CSV, Excel with clear column structure | Deterministic — read columns, map headers |
| `parse-pdf` | PDF codebooks, methodology docs | LLM-native — Claude reads and extracts variable tables |
| `parse-netcdf-meta` | NetCDF CF attributes, FGDC XML metadata | Deterministic — read attributes, Claude enriches |
| `parse-web` | REST endpoints, web documentation pages | Hybrid — fetch content, Claude extracts structured data |

**Variable Extraction Record** (intermediate format — formal schema):

```python
class VariableExtractionRecord(BaseModel):
    """Output of parser skills. One record per extracted variable."""
    original_name: str                    # Required. Variable name as it appears in the source
    description: str                      # Required. Human-readable description
    unit: str | None                      # e.g., "ug/m3", "count", "percent", "mm"
    data_type: str | None                 # One of: "integer", "float", "string", "boolean", "categorical"
    source_dataset: str                   # Required. e.g., "USDA_FARA", "PRISM", "ACAG_V5"
    source_format: str                    # Required. One of: "csv", "excel", "pdf", "netcdf", "xml", "web", "rest_api"
    spatial_resolution: str | None        # Free text; normalized later
    temporal_resolution: str | None       # Free text; normalized later
    temporal_coverage: str | None         # e.g., "2019", "2000-2023"
    coding_system: str | None             # e.g., "FIPS", "ICD-10", or null
    raw_context: str | None               # Additional context extracted from surrounding text
    confidence: float                     # Required. 0.0-1.0. Deterministic parsers: 1.0. LLM parsers: estimated.

class ExtractionResult(BaseModel):
    """Container for a full parser run."""
    source_dataset: str
    source_url_or_path: str
    extraction_date: str                  # ISO 8601
    parser_skill: str                     # e.g., "parse-tabular", "parse-pdf"
    status: str                           # One of: "success", "partial", "failed"
    variables: list[VariableExtractionRecord]
    notes: str | None                     # Parser-level notes (e.g., "skipped 20 admin/geometry fields")
```

Example:

```yaml
- original_name: "lapophalf"
  description: "Low access population at 1/2 mile"
  unit: "count"
  data_type: "integer"
  source_dataset: "USDA_FARA"
  source_format: "excel"
  spatial_resolution: "tract"
  temporal_resolution: "annual"
  temporal_coverage: "2019"
  coding_system: null
  raw_context: "Population count beyond 1/2 mile from supermarket"
  confidence: 1.0
```

**Confidence thresholds:**
- Below 0.5: rejected (not included in output)
- 0.5–0.8: flagged for human review regardless of autonomy mode
- Above 0.8: accepted

### Normalizer Skill

Takes Variable Extraction Records and standardizes them to canonical value sets:

- **Unit normalization** — maps to UCUM codes where applicable (e.g., "ug/m3" → `ug.m-3`, "micrograms per cubic meter" → `ug.m-3`, "mm" → `mm`, "percent" → `%`, "count" → `{count}`)
- **Data type mapping** — source-specific types to: `integer`, `float`, `string`, `boolean`, `categorical`
- **Spatial resolution standardization** — canonical enum: `point`, `grid_250m`, `grid_500m`, `grid_800m`, `grid_1km`, `grid_4km`, `census_block_group`, `census_tract`, `zcta5`, `county`, `state`, `national`, `global`
- **Temporal resolution standardization** — canonical enum: `sub_daily`, `daily`, `biweekly`, `monthly`, `annual`, `multi_year`, `static`
- **Description enrichment** — if raw description is terse, Claude adds context from its domain knowledge

Output: Normalized Variable Record (same schema, standardized values).

### Alignment Skill

The reasoning-heaviest skill. For each normalized variable:

1. **Search current ontology** via `search_classes` / `find_similar` — does this concept already exist?
2. **Search external ontologies** via `lookup_bioportal` / `lookup_ols` — is there an established class to reuse?
3. **Decide action:**
   - **Reuse** — exact match found externally, import via `import_external_class`
   - **Extend** — parent concept found, create subclass
   - **Create** — no match, create new class and propose placement in hierarchy
   - **Merge** — near-duplicate found in current ontology, use `propose_merge`
4. **In semi-interactive mode:** present decision and alternatives to human before executing

### Generator Skill

Handles bottom-up hierarchy construction:

- Groups aligned variables by domain (air quality, food access, climate, etc.)
- Proposes class hierarchy based on groupings
- Calls MCP tools to create OWL structure: classes, properties, annotations, restrictions
- Runs `validate_ontology` to check consistency after each batch

## Skills File Structure

Skills are markdown prompt files in the project's `.claude/skills/` directory. Each skill defines its purpose, available tools, and behavioral instructions.

```
.claude/skills/
  ontology-orchestrator.md      # Top-level entry point
  parse-tabular.md              # CSV/Excel parser
  parse-pdf.md                  # PDF codebook parser
  parse-netcdf-meta.md          # NetCDF/XML metadata parser
  parse-web.md                  # Web page/REST endpoint parser
  normalizer.md                 # Variable normalization
  alignment.md                  # Ontology cross-reference and placement
  generator.md                  # OWL hierarchy construction
```

**Skeleton of a skill file** (e.g., `alignment.md`):

```markdown
# Alignment Skill

## Purpose
Cross-reference normalized variables against the current ontology and
external ontologies (BioPortal, OLS) to decide: reuse, extend, create,
or merge.

## Available MCP Tools
- search_classes, find_similar (current ontology)
- lookup_bioportal, lookup_ols, get_external_class (external)
- import_external_class, create_class, propose_merge (write)

## Input
A list of Normalized Variable Records (from the Normalizer skill).

## Output
For each variable, an alignment decision:
- action: reuse | extend | create | merge
- target_iri: (if reuse/extend/merge)
- proposed_parent: (if create/extend)
- evidence: list of cross-reference matches considered

## Behavior
[Detailed prompt instructions for Claude's reasoning process,
including how to handle each autonomy mode]
```

The Orchestrator skill invokes sub-skills by instructing Claude to follow the workflow steps, calling the appropriate MCP tools at each stage. There is no programmatic dispatch — the orchestrator prompt defines the pipeline sequence, and Claude executes it step by step.

## MCP Server Design

### Server Structure

```
ontology-builder-mcp/
  server.py              # FastMCP entry point
  engine/
    store.py             # owlready2 wrapper — CRUD
    query.py             # search, hierarchy traversal, similarity
    xref.py              # BioPortal + OLS4 API clients
    merge.py             # merge/diff logic
    export.py            # OWL serialization, catalog generation
  models/
    schemas.py           # Input/output schemas for tool parameters
  data/
    ontology.owl         # Working ontology file
  config.yaml            # BioPortal API key, default namespaces
```

### MCP Tools

**Store (CRUD)**

| Tool | Parameters | Returns |
|---|---|---|
| `create_class` | `label`, `definition`, `parent_iri`, `source`, `original_name`, `annotations{}` | Class IRI |
| `create_property` | `label`, `domain_iri`, `range_type`, `property_type` (data/object) | Property IRI |
| `add_annotation` | `class_iri`, `annotation_property`, `value` | Confirmation |
| `update_class` | `class_iri`, `fields_to_update{}` | Updated class |
| `remove_class` | `class_iri`, `cascade` (bool) | Removed IRIs list |
| `get_class` | `class_iri` or `label` | Full class details with all properties and annotations |

**Query**

| Tool | Parameters | Returns |
|---|---|---|
| `search_classes` | `query`, `match_type` (fuzzy/exact/semantic), `limit` | Ranked list of matching classes |
| `get_hierarchy` | `root_iri` (optional), `depth` (optional) | Tree structure |
| `get_children` | `class_iri` | Direct subclasses |
| `get_ancestors` | `class_iri` | Path to root |
| `find_similar` | `label`, `definition`, `threshold` | Near-duplicates with similarity scores |
| `list_properties` | `class_iri` | All data + object properties |
| `validate_ontology` | — | Consistency report: errors, warnings, orphans |
| `get_stats` | — | Class count, depth distribution, sources covered |

**External Cross-Reference**

| Tool | Parameters | Returns |
|---|---|---|
| `lookup_bioportal` | `query`, `ontologies[]`, `limit` | Matched classes with IRI, label, definition, source ontology |
| `lookup_ols` | `query`, `ontologies[]`, `limit` | Same format |
| `get_external_class` | `iri`, `source` | Full details: definition, synonyms, hierarchy, mappings |
| `import_external_class` | `iri`, `source`, `parent_iri`, `annotations{}` | Local class IRI with equivalence/seeAlso link |

**Merge & Diff**

| Tool | Parameters | Returns |
|---|---|---|
| `propose_merge` | `class_iri_a`, `class_iri_b` | Preview: merged label, combined annotations, affected relationships |
| `execute_merge` | `class_iri_a`, `class_iri_b`, `keep` | Merged class IRI |
| `diff_ontologies` | `path_a`, `path_b` | Added/removed/modified classes and properties |
| `import_batch` | `variables[]` | Created class IRIs, skipped duplicates, conflicts flagged (does not resolve conflicts — returns them for the Alignment skill to handle) |
| `prefetch_xref` | `labels[]`, `ontologies[]` | Cached result count (batch pre-fetches BioPortal/OLS for all labels to warm the cache) |

**Export & Catalog**

| Tool | Parameters | Returns |
|---|---|---|
| `export_owl` | `format` (turtle/rdfxml/ntriples/jsonld), `output_path` | File path |
| `export_catalog` | `format` (markdown/json/yaml), `output_path` | File path |
| `get_provenance` | `class_iri` | Full history: creator, source, date, cross-references, approval |

### Key Design Decisions

**Namespace strategy:**
- Local ontology: `http://spacescans.org/ontology/spaceo#` (configurable)
- Imported external classes keep their original IRIs
- Linked via `owl:equivalentClass` (exact match) or `rdfs:seeAlso` (related)

**Persistence:**
- owlready2's SQLite3 backend is the runtime persistence layer (the source of truth while the server is running)
- `export_owl` produces a Turtle serialization for git version control — this is a snapshot, not the runtime store
- On server start: load from SQLite3 if it exists, otherwise import from OWL file
- owlready2 handles OWL natively; rdflib is used only for Turtle/JSON-LD serialization (owlready2's native export is RDF/XML only). Note: owlready2→rdflib bridge requires care to avoid metadata loss during round-tripping.

**Cross-reference caching:**
- BioPortal/OLS results cached in SQLite with 7-day TTL, persists across server restarts
- **Batch pre-fetch strategy:** before the Alignment skill processes variables one by one, the orchestrator calls a `prefetch_xref` tool that sends all variable labels in a single pass, batching BioPortal queries (max 15 req/s on free tier). Results are cached so per-variable alignment hits cache, not the API.
- OLS4 has no API key but undocumented rate limits; same batch + cache strategy applies

**Similarity search (v1):**
- Token-level Jaccard similarity on tokenized labels and definitions (combined score: 0.7 * label_similarity + 0.3 * definition_similarity)
- Tokenization: split on whitespace, underscores, and CamelCase boundaries (e.g., `LowAccessPopulation_HalfMile` → `["low", "access", "population", "half", "mile"]`)
- Configurable threshold (default 0.7)
- `search_classes` with `match_type=semantic` falls back to fuzzy matching in v1 (semantic search deferred until embedding model is added)

**Annotation property vocabulary:**

All classes created by the agent use these annotation properties:

| Property | Required | Source |
|---|---|---|
| `rdfs:label` | Yes | Canonical variable name |
| `skos:definition` | Yes | Variable definition |
| `dcterms:source` | Yes | Source dataset name |
| `dcterms:created` | Yes | ISO 8601 creation date |
| `spaceo:originalName` | Yes | Original variable name from data dictionary |
| `spaceo:confidence` | Yes | Extraction confidence (0.0-1.0) |
| `spaceo:approvalMethod` | Yes | One of: `automatic`, `human_approved`, `human_modified` |
| `spaceo:spatialResolution` | No | Canonical spatial resolution |
| `spaceo:temporalResolution` | No | Canonical temporal resolution |
| `skos:altLabel` | No | Synonyms or alternative names |

## Data Flow — End-to-End Example

### Phase 1: Build from Scratch (3 sources)

User provides USDA FARA (Excel), PRISM (PDF + NetCDF metadata), ACAG V5 (web + NetCDF). Mode: semi-interactive.

**USDA FARA:**
- `parse-tabular` reads Excel "Variable Lookup" tab -> 147 records (high confidence)
- Normalizer standardizes -> 147 normalized records
- Alignment finds ExO:food_environment via BioPortal
- Agent pauses: proposes SocialEnvironment > FoodEnvironment > FoodAccess hierarchy with distance-threshold subgroups
- Human approves
- Generator creates 147 OWL classes, validates

**PRISM:**
- `parse-pdf` reads PRISM_datasets.pdf -> 11 variables
- `parse-netcdf-meta` enriches with exact units from FGDC XML
- Alignment finds ENVO matches for precipitation, temperature concepts
- Agent pauses: proposes NaturalEnvironment > Climate hierarchy
- Human approves with modification
- Generator creates 11 classes with ENVO imports, validates

**ACAG V5:**
- `parse-web` fetches ACAG site documentation
- `parse-netcdf-meta` reads CF attributes from .nc files -> 8 variables
- Alignment finds CHEBI matches for sulfate, ammonium
- Agent pauses: proposes NaturalEnvironment > AirQuality > ParticulateMatter hierarchy
- Human approves
- Generator creates 8 classes, validates

Final: export_owl -> ontology.ttl, export_catalog -> catalog.md. 166 classes, 3 sources, 3 top-level domains.

### Phase 2: Extend with EPA Walkability

User provides EPA Walkability (ArcGIS REST + PDF). Mode: automatic.

- Orchestrator loads existing ontology
- `parse-web` fetches ArcGIS REST endpoint, `parse-pdf` reads methodology PDF -> ~30 core variables
- Alignment auto-classifies under BuiltEnvironment > Walkability hierarchy
- Generator creates 30 classes, validates
- diff_ontologies: +30 classes, +1 top-level domain, 0 conflicts

### Resulting Hierarchy

```
ExposomeOntology
  NaturalEnvironment
    AirQuality (ACAG)
      ParticulateMatter
        PM25 [owl:equivalentClass CHEBI:...]
        BlackCarbon
        Sulfate [owl:equivalentClass CHEBI:...]
        Nitrate
        Ammonium [owl:equivalentClass CHEBI:...]
        OrganicMatter
        MineralDust
        SeaSalt
    Climate (PRISM)
      Temperature
      Precipitation [owl:equivalentClass ENVO:...]
      Humidity
      VaporPressure
      SolarRadiation
  BuiltEnvironment
    Walkability (EPA)
      LandUseDensity
      LandUseDiversity
      StreetNetworkDesign
      TransitAccess
      Accessibility
  SocialEnvironment
    FoodEnvironment [owl:equivalentClass ExO:0000245]
      FoodAccess (USDA FARA)
        LowAccessPopulation_HalfMile
        LowAccessPopulation_1Mile
        ...
```

## V1 Scope

### In Scope

| Component | Deliverable |
|---|---|
| MCP Server | Store, Query, External Xref, Export tool groups fully implemented. Merge & Diff in basic form |
| Parser Skills | `parse-tabular`, `parse-pdf`, `parse-netcdf-meta`, `parse-web` |
| Normalizer Skill | Unit, type, and resolution standardization |
| Alignment Skill | BioPortal cross-reference (ExO, ENVO, CHEBI, HHEAR). All three autonomy modes |
| Generator Skill | Bottom-up hierarchy construction, OWL class/property creation |
| Orchestrator Skill | Both workflows (scratch + extend), autonomy mode selection, provenance |
| Test sources | USDA FARA, PRISM, ACAG (scratch) + EPA Walkability (extend) |
| Output | OWL/Turtle file + markdown catalog |

### Out of Scope for V1

| Item | Reason |
|---|---|
| Embedding-based semantic similarity | Token-level Jaccard sufficient for v1 variable counts |
| ROBOT CLI integration | owlready2 handles v1 needs |
| SPARQL query endpoint | Direct MCP tool queries sufficient |
| SPACESCANS web app integration | MCP server is ready; wiring is a separate effort |
| All 14 SPACESCANS sources | V1 proves pipeline with 4; remaining 10 follow same pattern |
| Formal ontology versioning (versionIRI) | Git versioning of Turtle file sufficient for v1 |

### Success Criteria

1. Agent parses USDA FARA, PRISM, and ACAG data dictionaries and produces a valid OWL ontology with no reasoner errors
2. Ontology reuses classes from ExO/ENVO/CHEBI rather than creating redundant concepts
3. Adding EPA Walkability extends the ontology without breaking existing classes
4. All three autonomy modes work correctly
5. Exported markdown catalog is human-readable with full provenance per variable

## Implementation Order

| Phase | Components | Enables |
|---|---|---|
| **1. MCP Server core** | Store (CRUD) + Query + Export tools, owlready2 engine, Turtle serialization | Basic ontology CRUD and manual testing |
| **2. Parsers + Normalizer** | `parse-tabular` + `parse-pdf` + `parse-netcdf-meta` + `parse-web` skills, Normalizer skill | Data ingestion pipeline, can test extraction independently |
| **3. External Xref** | BioPortal/OLS4 API clients, `prefetch_xref`, cross-ref cache | Alignment skill can cross-reference |
| **4. Alignment + Generator** | Alignment skill, Generator skill, Merge & Diff tools | Full pipeline from dictionary to OWL |
| **5. Orchestrator + polish** | Orchestrator skill, autonomy modes, provenance logging, end-to-end validation with 4 test sources | Complete system |

Each phase produces a testable artifact. Phase 1 can be validated with manual MCP tool calls before any skill exists.

## Tech Stack

| Layer | Technology |
|---|---|
| MCP Server | Python + FastMCP |
| OWL Engine | owlready2 + rdflib |
| External Ontology APIs | BioPortal REST v1, OLS4 REST |
| Cross-ref Cache | SQLite |
| Skills | Claude Code custom skills (markdown prompt files) |
| Ontology Persistence | OWL file (Turtle serialization) |
| Version Control | Git |
