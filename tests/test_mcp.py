import asyncio

from fastmcp import Client

from mcp_tools_swebench_ import MCPServer

EXPECTED_TOOLS = {
    "read_file",
    "edit_file",
    "list_files",
    "search_code",
    "search_function_or_class_definition_in_code",
    "find_references",
    "run_tests",
    "get_patch",
    "run_command",
}


def test_tools_registered_with_description(repo):
    async def go():
        async with Client(MCPServer().server) as c:
            return await c.list_tools()

    tools = asyncio.run(go())
    assert {t.name for t in tools} == EXPECTED_TOOLS
    assert all(t.description for t in tools)


def test_call_tool_through_protocol(repo):
    async def go():
        async with Client(MCPServer().server) as c:
            return await c.call_tool("read_file", {"filepath": "README.md"})

    res = asyncio.run(go())
    assert "1: hello" in str(res)
