# Search Ontology

## Purpose
Search and browse the current ontology. Find classes by label, definition, or similarity. Inspect the hierarchy. Show statistics.

## When to Use
- User asks "does X exist in the ontology?"
- User wants to browse what concepts are present
- User asks "show me the hierarchy" or "what's under Y?"
- User wants to find similar or related concepts
- User asks for ontology statistics

## Input
The user provides one of:
- **search query**: A term, phrase, or definition fragment to search for
- **class name or IRI**: To look up a specific class
- **parent class**: To browse children/descendants
- **no input**: To show overall stats and top-level structure

If the intent is ambiguous (search vs. browse vs. stats), ask a clarifying question.

## Process

### Mode A: Find a concept by name or definition
Call `search_classes` with the query (exact label match first).
If no results: call `find_similar` with the query.

For each result found, display:
```
[IRI] "[label]"
  Definition: [skos:definition]
  Parent: [parent class label]
  Source: [dcterms:source]
```

If multiple results: list them ranked by relevance and ask if the user wants to drill into any of them.

### Mode B: Inspect a specific class
When the user provides a class name or IRI:
Call `get_class` to retrieve full metadata.

Display all annotations:
```
Class: [label] ([IRI])
  Parent: [parent]
  Definition: [skos:definition]
  Source: [dcterms:source]
  Created: [dcterms:created]
  Original name: [spaceo:originalName]
  Confidence: [spaceo:confidence]
  Approval: [spaceo:approvalMethod]
  Unit: [spaceo:unit]
  Spatial resolution: [spaceo:spatialResolution]
  Temporal resolution: [spaceo:temporalResolution]
  Cross-references: [owl:equivalentClass / rdfs:seeAlso]
```

Then call `get_children` to list immediate subclasses (if any).

### Mode C: Browse hierarchy
When the user asks to see structure or what's under a given class:
Call `get_hierarchy` to retrieve the tree.
If a parent class is specified, show only that subtree.

Display as an indented tree:
```
[RootClass]
  [ChildClass1]
    [LeafClassA]
    [LeafClassB]
  [ChildClass2]
```

### Mode D: Ontology statistics
When the user asks for stats, a summary, or an overview:
Call `get_stats` and present:
- Total number of classes
- Number of top-level domain classes
- Number of external classes imported
- Annotation completeness (% with definition, source, etc.)
- Any flagged issues (missing required annotations, orphan classes)

## Output Format
Plain text summary, formatted for readability. When showing a list of results, number them so the user can reference them by number for follow-up actions (e.g., "add a child to #3").

## Available MCP Tools
- `search_classes` — exact label search
- `find_similar` — fuzzy label/definition search
- `get_class` — retrieve full class metadata
- `get_children` — list immediate subclasses of a class
- `get_hierarchy` — retrieve full or partial class tree
- `get_stats` — ontology-level statistics and health indicators
