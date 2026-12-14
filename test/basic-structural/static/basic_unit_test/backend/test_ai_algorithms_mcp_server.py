"""Tests of the ai_algorithms MCP server with FastMCP's in-memory client (no network)."""
# pylint: disable=invalid-name,missing-function-docstring
import asyncio

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from ai_platform.backend.ui_layer.mcp.ai_algorithms_mcp_server import mcp


def _call(name, arguments):
    async def go():
        async with Client(mcp) as client:
            return await client.call_tool(name, arguments)
    return asyncio.run(go())


def test_lists_all_tools():
    async def go():
        async with Client(mcp) as client:
            return {t.name for t in await client.list_tools()}
    assert asyncio.run(go()) == {"ocr", "translate", "zero_shot", "keywords", "analyze",
                                 "kg_query", "available_methods", "greedy_select", "knapsack",
                                 "lcs", "viterbi", "perceptron", "rnn", "clip", "simclr",
                                 "pii", "documents"}


def test_available_methods():
    data = _call("available_methods", {}).data
    assert "supervised" in data and "svm" in data["supervised"]


def test_kg_query(tmp_path):
    ttl = tmp_path / "g.ttl"
    ttl.write_text('@prefix ex: <http://e/> .\nex:a ex:p "x" .\n', encoding="utf-8")
    data = _call("kg_query", {"ttl": str(ttl), "sparql": "SELECT ?s WHERE { ?s ?p ?o }"}).data
    assert data["count"] == 1


def test_error_is_tool_error():
    with pytest.raises(ToolError, match="no such file"):
        _call("kg_query", {"ttl": "/nonexistent.ttl", "sparql": "SELECT * WHERE {?s ?p ?o}"})
    with pytest.raises(ToolError):
        _call("zero_shot", {"texts": ["a"], "labels": []})
