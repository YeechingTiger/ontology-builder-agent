# mcp.server.fastmcp stub for Python 3.9 compatibility
# Provides the minimal FastMCP interface used by server.py and test_server.py
from __future__ import annotations
import functools
from typing import Any, Callable, List


class ToolInfo:
    """Represents a registered MCP tool."""

    def __init__(self, name: str, func: Callable, description: str = ""):
        self.name = name
        self.func = func
        self.description = description

    def __repr__(self):
        return f"ToolInfo(name={self.name!r})"


class FastMCP:
    """Minimal stub of the FastMCP server class."""

    def __init__(self, name: str = ""):
        self._name = name
        self._tools: List[ToolInfo] = []

    def tool(self, name: str = None, description: str = ""):
        """Decorator to register a function as an MCP tool."""
        def decorator(func: Callable) -> Callable:
            tool_name = name if name is not None else func.__name__
            tool_description = description or (func.__doc__ or "")
            self._tools.append(ToolInfo(name=tool_name, func=func, description=tool_description))

            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                return func(*args, **kwargs)

            return wrapper

        # Support both @mcp.tool() and @mcp.tool (no-call form)
        if callable(name):
            # Called as @mcp.tool without parentheses
            func = name
            tool_name = func.__name__
            tool_description = func.__doc__ or ""
            self._tools.append(ToolInfo(name=tool_name, func=func, description=tool_description))

            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                return func(*args, **kwargs)

            return wrapper

        return decorator

    def list_tools(self) -> List[ToolInfo]:
        """Return all registered tools."""
        return list(self._tools)

    def run(self, transport: str = "stdio"):
        """Run the MCP server (stub: does nothing)."""
        pass
