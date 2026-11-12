import shlex
from typing import Any, cast

from fastmcp import Client
from fastmcp.client.client import CallToolResult
from fastmcp.client.transports import StdioTransport

from sandbox.enums import TransportType


@dataclass
class TransportData:
    type: TransportType
    data: str


class McpClient:

    # to protect more the code in executed in. mcp client
    def __init__(self, transport: TransportData) -> None:
        self.client: Any
        if transport.type is TransportType.STDIO:
            parts = shlex.split(transport.data)
            cmd = parts[0]
            args = parts[1:]
            host_mcp = StdioTransport(command=cmd, args=args)
            self.client = Client(host_mcp)
        else:
            self.client = Client(transport.data)

    async def get_tools(self) -> list:
        async with self.client:
            tools = await self.client.list_tools()
        return cast(list[Any], tools)

    async def call_tool(
            self,
            function: str,
            args: dict[str, Any]
    ) -> CallToolResult:
        async with self.client:
            result = await self.client.call_tool(f"{function}", args)
            return cast(CallToolResult, result)
