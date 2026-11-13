from typing import Any
from pathlib import Path
from fastmcp import Client
from fastmcp.client.client import CallToolResult

from sandbox.models import TransportType


class McpClient:

    def __init__(self, transport_type: TransportType) -> None:

        # if transport_type is stdio ... do with file
        # else do with http

        # to do cleaner later
        script_path = (
            Path(__file__).parent / "../../mcp_tools_mbpp.py"
        ).resolve()
        self.client = Client(script_path)

    async def get_tools(self) -> list[Any]:
        async with self.client:
            tools: list[Any] = await self.client.list_tools()
        return tools

    async def call_tool(
            self,
            function: str,
            args: dict[str, Any]
    ) -> CallToolResult:
        async with self.client:
            result = await self.client.call_tool(f"{function}", args)
            return result
