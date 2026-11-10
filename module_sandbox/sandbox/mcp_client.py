from pathlib import Path
from typing import Any

from fastmcp import Client
from fastmcp.client.client import CallToolResult

from sandbox.enums import TransportType


class McpClient:

    def __init__(self, transport_type: TransportType) -> None:

        # if transport_type is stdio ... do with file
        # else do with http
        self.client = Client(Path("mcp_tools_mbpp.py"))

    async def get_tools(self) -> list:
        async with self.client:
            tools = await self.client.list_tools()
        print("SUCCESS HAVE TOOLS")
        return tools

    async def call_tool(
            self,
            function: str,
            args: dict[str, Any]
    ) -> CallToolResult:
        async with self.client:
            result = await self.client.call_tool(f"{function}", args)
            return result
