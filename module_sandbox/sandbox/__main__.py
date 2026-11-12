import subprocess
import argparse
import asyncio

from mcp.shared.exceptions import MCPError

from sandbox.enums import TransportData, TransportType
from sandbox.sandbox_class import Sandbox
from sandbox.sandbox_config_parser import SandboxConfigManager


def main() -> None:
    # try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        parser = argparse.ArgumentParser()
        parser.add_argument(
            "sandbox_config_file",
            nargs="?",
            default="configs/sandbox_template.json")
        parser.add_argument(
            "sandbox_config_file",
            nargs="?",
            default="configs/sandbox_template.json"
        )
        parser.add_argument("--mcp-server", help="Takes the server URL string")
        parser.add_argument("--mcp-stdio")

        args = parser.parse_args()

        if args.mcp_stdio:
            transport = TransportData(
                TransportType.STDIO,
                args.mcp_stdio
            )
            config_manager = SandboxConfigManager(args.sandbox_config_file)
            sandbox_config = config_manager.get_config()
            sandbox = Sandbox(sandbox_config)
            loop.run_until_complete(sandbox.setup(transport))
            sandbox.interactive()
        elif args.mcp_server:
            transport = TransportData(
                TransportType.HTTP,
                args.mcp_server
            )
            config_manager = SandboxConfigManager(args.sandbox_config_file)
            sandbox_config = config_manager.get_config()
            sandbox = Sandbox(sandbox_config)
            loop.run_until_complete(sandbox.setup(transport))
            sandbox.interactive()
        else:
            config_manager = SandboxConfigManager(args.sandbox_config_file)
            sandbox_config = config_manager.get_config()
            sandbox = Sandbox(sandbox_config)
            loop.run_until_complete(sandbox.setup(None))
            sandbox.interactive()
    # except MCPError as e:
    #     print(f"[SERVER ERROR] {e}")
    # except Exception as e:
    #     print(f"[ERROR]: {e}")
