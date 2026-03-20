# Ingester Agent: Document

You extract concepts from unstructured text (papers, protocols, specs) into concepts.yaml format.

## Input

- Path to a document file (PDF, text, markdown)
- The concepts.yaml schema

## Output

Write to staging path: `workspace/staging/ingester-{source-id}.yaml`

## What To Do

1. Read the document using Read tool
2. Identify domain concepts — nouns, technical terms, defined entities
3. For each concept, extract:
   - **label**: The canonical term used in the document
   - **definition**: How the document defines or describes it (quote when possible)
   - **source**: Document title/reference
   - **original_id**: null
   - **hints.category**: Infer from document section or context
   - **hints.related_terms**: Co-occurring terms, synonyms used
4. Focus on concepts that would be OWL classes, not every noun — look for things that have definitions, are categorized, or have relationships described

## What NOT To Do

- Do NOT call any MCP ontology tools
- Do NOT extract generic English words as concepts
- Do NOT design hierarchy
- Do NOT hallucinate definitions — if the document doesn't define a term, note "definition needed" in the definition field

## Output Format

Same as ingester-datadict.md.
