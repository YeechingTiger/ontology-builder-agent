# Tests for the 14 core MCP tools
import pytest
from server import create_server


@pytest.fixture
def server(temp_onto):
    return create_server(temp_onto)


def _tool_names(server):
    return list(server._tool_manager._tools.keys())


def test_server_has_read_tools(server):
    tools = _tool_names(server)
    assert "get_hierarchy" in tools
    assert "get_class" in tools
    assert "search_classes" in tools


def test_server_has_external_tool(server):
    tools = _tool_names(server)
    assert "lookup_bioportal" in tools


def test_server_has_build_tools(server):
    tools = _tool_names(server)
    assert "create_class" in tools
    assert "create_property" in tools
    assert "add_annotation" in tools
    assert "add_restriction" in tools
    assert "add_disjoint" in tools
    assert "update_class" in tools
    assert "remove_class" in tools


def test_server_has_validate_tools(server):
    tools = _tool_names(server)
    assert "validate_ontology" in tools
    assert "sparql_query" in tools
    assert "run_reasoner" in tools


def test_server_has_export_tools(server):
    tools = _tool_names(server)
    assert "export_owl" in tools
    assert "export_catalog" in tools


def test_server_has_exactly_14_tools(server):
    tools = _tool_names(server)
    assert len(tools) == 16, f"Expected 16 tools, got {len(tools)}: {sorted(tools)}"
