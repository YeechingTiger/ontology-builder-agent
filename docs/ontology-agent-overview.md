# Ontology Agent: Design Overview

## The Problem

Building an OWL ontology requires two distinct types of expertise:

1. **Domain knowledge** — understanding what concepts mean, how they relate, what matters
2. **Ontology engineering** — translating domain knowledge into formal OWL structures (hierarchies, restrictions, axioms) following established best practices

A human ontologist does both. This is expensive, slow, and doesn't scale. The question: **can an AI agent handle the engineering while a human provides the domain knowledge?**

## The Insight

Ontology engineering is not creative — it's principled. Every decision an ontologist makes traces back to documented methodology:

- Where to place a concept → genus-differentia reasoning (Aristotelian definition)
- Whether to add restrictions → determined by competency questions
- Which OWL pattern to use → determined by what questions the ontology must answer
- How to evaluate external matches → read the label AND definition, check specificity

These are teachable, testable rules — not intuition. An AI agent can follow them if they're made explicit.

## Architecture

```
┌─────────────────────────────────────────────────┐
│              ORCHESTRATOR (Claude)                │
│  Manages state machine, dispatches sub-agents,   │
│  makes all write decisions, surfaces ambiguity    │
├─────────────────────────────────────────────────┤
│                                                   │
│  INGEST ──→ SCAFFOLD ──→ REFINE ──→ EMIT         │
│  (extract)  (design)    (evaluate)  (export)      │
│                                                   │
│  Files on disk:                                   │
│  concepts.yaml  decisions.yaml  status.yaml       │
│                                                   │
└────────────────────┬────────────────────────────┘
                     │
              16 MCP Tools
              (OWL engine)
                     │
         ┌───────────┴───────────┐
         │   owlready2 + SQLite  │
         │   BioPortal API       │
         │   HermiT Reasoner     │
         └───────────────────────┘
```

### The Pipeline

| Stage | What happens | Who does it |
|-------|-------------|-------------|
| **Scope** | Elicit design decisions + competency questions | Agent asks, human decides |
| **Ingest** | Extract raw concepts from any source (data dictionary, document, conversation, OWL file) | Sub-agent per source |
| **Scaffold** | Design hierarchy from raw concepts using genus-differentia reasoning | Sub-agent proposes, human approves |
| **Refine** | Deep evaluation per concept: duplicate check, BioPortal lookup, placement confirmation | Sub-agent per subtree |
| **Model** | Add restrictions, properties, disjointness based on CQ requirements | Orchestrator directly |
| **Validate** | Structural checks, SPARQL CQ testing, reasoner consistency | Sub-agent |
| **Emit** | Export OWL + catalog + provenance report | Orchestrator |

### What Makes This Work

**1. Separation of concerns.** The human provides domain knowledge. The agent provides engineering discipline. Neither does the other's job.

**2. File-based persistence.** All state lives on disk (concepts.yaml, decisions.yaml, status.yaml). Sessions can be interrupted and resumed. Nothing depends on conversation memory.

**3. Full provenance.** Every decision is logged with reasoning, timestamps, and confidence scores. The ontology is fully auditable — you can trace why any concept was placed where it is, what BioPortal matches were considered and rejected, and what alternatives were evaluated.

**4. Sub-agent isolation.** Each sub-agent has a focused role (ingest, group, evaluate, validate). Sub-agents read; only the orchestrator writes. This prevents conflicts and ensures consistency.

**5. Human checkpoints.** The agent runs autonomously between checkpoints but surfaces ambiguous decisions (confidence < 0.7) for human review. Two mandatory checkpoints: hierarchy approval and low-confidence decisions.

## How It Maps to Human Ontologist Work

| What a human ontologist does | What the agent does | How |
|------------------------------|--------------------|----|
| Ask stakeholders what the ontology is for | SCOPE phase: asks 5 design questions, elicits competency questions | Guided conversation from `design-choices.md` |
| Read and understand the domain material | INGEST phase: extracts concepts from any input source into structured YAML | Ingester sub-agents (4 variants) |
| Sketch a taxonomy on a whiteboard | SCAFFOLD phase: clusters concepts, proposes hierarchy with genus-differentia justification | Grouper sub-agent |
| Check BioPortal/OLS for existing terms | REFINE phase: searches BioPortal for every domain concept, evaluates each result | Evaluator sub-agents, guided by `external-alignment.md` |
| Evaluate: "Is this really the same concept?" | Reads candidate label AND definition, checks specificity, distinguishes quality from measurement | Rules from `external-alignment.md` (cited from OBO/W3C) |
| Decide which OWL constructs to use | Maps competency questions to modeling patterns | Decision framework from `modeling-patterns.md` (9 patterns, all cited) |
| Build in Protégé | Calls 16 MCP tools (create_class, add_restriction, etc.) | owlready2 engine |
| Validate with reasoner | Runs HermiT, tests CQs with SPARQL, structural validation | Validator sub-agent |
| Export and document | Exports OWL + human-readable catalog + provenance report | Export tools |

## The Knowledge Engineering Approach

The agent's knowledge is not "what Claude happens to know about ontologies." It's **codified, cited, and testable:**

### Reference Documents

| Document | What it contains | Sources |
|----------|-----------------|---------|
| `design-choices.md` | 5 fundamental design decisions every ontology project faces | Ontology engineering practice |
| `external-alignment.md` | How to evaluate BioPortal/OLS matches — label, definition, specificity, quality vs measurement | OBO Foundry practices |
| `modeling-patterns.md` | 9 CQ-to-OWL pattern mappings with citations | W3C OEP, OBO Academy, Noy & McGuinness 2001 |

### 9 Modeling Patterns (Cited)

| # | Pattern | When CQs ask... | Source |
|---|---------|-----------------|--------|
| 1 | Simple Taxonomy | "What types of X exist?" | Noy & McGuinness 2001 |
| 2 | Existential Restrictions | "What X has relationship to Y?" | OBO Academy |
| 3 | Defined Classes | "Classify X automatically" | OBO Academy |
| 4 | Disjointness | "Can X be both A and B?" | OBO Academy |
| 5 | Value Partition | "What are the valid values of X?" | Rector 2005, W3C |
| 6 | Part-Whole | "What are the parts of X?" | Rector & Welty, W3C |
| 7 | N-ary Relations | "Relate X, Y, and Z together" | Noy & Rector 2006, W3C |
| 8 | Object Properties | "If X→Y and Y→Z, then X→Z?" | OBO Academy |
| 9 | Quality/Measurement | "What does this variable measure?" | BFO, OBO Foundry |

The key: **competency questions determine which patterns are needed.** The agent doesn't guess — it maps CQs to patterns using a documented, verifiable framework.

### Immutable Principles

These apply to every ontology, every domain, regardless of design choices:

- Every class has a label and a definition
- SubClassOf means IS-A (testable: "every instance of child is also an instance of parent")
- Hierarchy is concept-centric (source is metadata, not structure)
- Siblings at the same generality level
- Genus-differentia for every placement ("an X that Y")
- Always check for duplicates before creating
- Always check external ontologies before creating
- Validate before export

## How We Built and Tested It

### Test-Driven Development for Skills

The agent's behavior is defined by a **skill file** (a structured prompt). We tested it using the same TDD discipline used for code:

**RED (baseline without skill):** We ran 3 pressure scenarios without the skill and documented failures:

| Scenario | Failures |
|----------|----------|
| "Add one concept quickly" | Skipped gate, skipped BioPortal, no file protocol, no provenance |
| "Build from 15 variables" | No hierarchy approval, no sub-agents, source-centric naming, no provenance |
| "Resume after restart" | Worked (files are self-explanatory) — validates the file-based design |

**GREEN (with skill):** Same scenarios with the skill loaded — all failures corrected. The agent:
- Checked design-decisions.md before any write
- Wrote concepts to YAML before calling MCP tools
- Checked BioPortal for every domain concept
- Logged every decision with reasoning
- Presented hierarchy for human approval
- Used concept-centric naming

**REFACTOR:** Identified common rationalizations and added explicit counters ("Red Flags" table in the skill).

## What This Means

The agent doesn't replace domain expertise. A climate scientist still needs to say "vapor pressure deficit is a humidity measure, not a pressure measure." But the agent handles everything that follows from that decision — the formal OWL engineering, the BioPortal evaluation, the hierarchy design, the validation, the export.

The result: an ontology that is:
- **Formally correct** — every axiom follows OWL semantics
- **Externally aligned** — every domain concept checked against standard ontologies
- **Fully auditable** — every decision logged with reasoning and citations
- **Resumable** — all state on disk, no dependency on conversation context
- **Consistent** — same engineering principles applied to every concept

This is not "AI generating an ontology." It's **AI doing the engineering work that a human ontologist would do, following the same methodology, with the same references, producing the same artifacts** — but faster, more consistently, and with complete provenance.
