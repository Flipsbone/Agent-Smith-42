import logging
import os
import shlex
from typing import Any

from fastmcp import Client
from fastmcp.client.transports import StdioTransport
from mcp.types import Prompt, Resource, Tool

from sandbox.models import TransportData, TransportType

logger = logging.getLogger(__name__)


class McpClient:
    def __init__(self, transport: TransportData) -> None:
        self.client: Any
        logger.info(transport)
        if transport.type is TransportType.STDIO:
            parts = shlex.split(transport.data)
            env = dict(transport.env) if transport.env else {}
            if "TESTBED_PATH" not in env and "TESTBED_PATH" in os.environ:
                env["TESTBED_PATH"] = os.environ["TESTBED_PATH"]
            cmd = parts[0]
            args = parts[1:]
            host_mcp = StdioTransport(
                command=cmd,
                args=args,
                env=env or None)
            self.client = Client(host_mcp)
        else:
            self.client = Client(transport.data)

    async def list_tools(self) -> list[Tool]:
        async with self.client:
            tools: list[Tool] = await self.client.list_tools()
        return tools

    async def list_resources(self) -> list[Resource]:
        async with self.client:
            resources: list[Resource] = await self.client.list_resources()
            return resources

    async def list_prompts(self) -> list[Prompt]:
        async with self.client as cli:
            prompts: list[Prompt] = await cli.list_prompts()
            return prompts

    async def call_ressource(self, uri: str) -> Any:
        async with self.client:
            result = await self.client.read_resource(uri)
            return result

    async def call_prompt(self, function: str, args: dict[str, Any]) -> Any:
        async with self.client:
            result = await self.client.get_prompt(f"{function}", args)
            return result

    async def call_tool(self, function: str, args: dict[str, Any]) -> Any:
        async with self.client:
            result = await self.client.call_tool(f"{function}", args)
            return result
