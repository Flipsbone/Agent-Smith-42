import logging
import shlex
from typing import Any

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from mcp.types import Prompt, Tool

from sandbox.models import TransportData, TransportType

logger = logging.getLogger(__name__)


class McpClient:
    # to protect more the code in executed in. mcp client
    def __init__(self, transport: TransportData) -> None:
        self.client: Any
        logger.info(transport)
        if transport.type is TransportType.STDIO:
            parts = shlex.split(transport.data)
            cmd = parts[0]
            args = parts[1:]
            host_mcp = StdioTransport(command=cmd, args=args)
            self.client = Client(host_mcp)
        else:
            self.client = Client(transport.data)

    async def get_tools(self) -> list[Tool]:
        async with self.client:
            tools: list[Tool] = await self.client.list_tools()
        return tools

    async def call_tool(self, function: str, args: dict[str, Any]) -> Any:
        async with self.client:
            result = await self.client.call_tool(f"{function}", args)
            return result

    async def get_prompts(self) -> list[Prompt]:
        async with self.client as cli:
            prompts = await cli.list_prompts()
            print(prompts)
            return prompts