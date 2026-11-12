import shlex
from typing import Any

from fastmcp import Client
from fastmcp.client.client import CallToolResult
from fastmcp.client.transports import StdioTransport

from sandbox.enums import TransportData, TransportType


class McpClient:

    def __init__(self, transport: TransportData) -> None:
        if transport.type is TransportType.STDIO:
            parts = shlex.split(transport.data)
            cmd = parts[0]
            args = parts[1:]
            sub_process = StdioTransport(command=cmd, args=args)
            self.client = Client(sub_process)
        else:
            self.client = Client(transport.data)

    async def get_tools(self) -> list:
        async with self.client:
            tools = await self.client.list_tools()
        return tools

    async def call_tool(
            self,
            function: str,
            args: dict[str, Any]
    ) -> CallToolResult:
        async with self.client:
            result = await self.client.call_tool(f"{function}", args)
            return result

# to protect more the code in executed in. mcp client