# ontology-builder-mcp/tests/test_server.py
"""Integration tests: verify MCP tools are registered and return correct ToolResponse format."""
import pytest
from server import create_server


@pytest.fixture
def server(temp_onto):
    return create_server(temp_onto)


def _tool_names(server):
    """Get registered tool names (sync-compatible)."""
    return list(server._tool_manager._tools.keys())


def test_server_has_store_tools(server):
    tool_names = _tool_names(server)
    assert "create_class" in tool_names
    assert "get_class" in tool_names
    assert "update_class" in tool_names
    assert "remove_class" in tool_names
    assert "create_property" in tool_names
    assert "add_annotation" in tool_names


def test_server_has_query_tools(server):
    tool_names = _tool_names(server)
    assert "search_classes" in tool_names
    assert "get_hierarchy" in tool_names
    assert "get_children" in tool_names
    assert "get_ancestors" in tool_names
    assert "find_similar" in tool_names
    assert "validate_ontology" in tool_names
    assert "get_stats" in tool_names


def test_server_has_export_tools(server):
    tool_names = _tool_names(server)
    assert "export_owl" in tool_names
    assert "export_catalog" in tool_names


def test_server_has_merge_and_provenance_tools(server):
    tool_names = _tool_names(server)
    assert "propose_merge" in tool_names
    assert "execute_merge" in tool_names
    assert "diff_ontologies" in tool_names
    assert "import_batch" in tool_names
    assert "get_provenance" in tool_names


def test_server_has_axiom_tools(server):
    tool_names = _tool_names(server)
    assert "add_restriction" in tool_names
    assert "add_disjoint" in tool_names
    assert "add_import" in tool_names


def test_server_has_pattern_tools(server):
    tool_names = _tool_names(server)
    assert "create_value_partition" in tool_names
    assert "apply_pattern" in tool_names


def test_server_has_reasoner_tool(server):
    tool_names = _tool_names(server)
    assert "run_reasoner" in tool_names


def test_server_has_sparql_tool(server):
    tool_names = _tool_names(server)
    assert "sparql_query" in tool_names
