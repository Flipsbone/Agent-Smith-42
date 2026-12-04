import argparse
import asyncio

from mcp.shared.exceptions import MCPError

from sandbox.errors.exceptions import SandboxConfigError
from sandbox.models.execution_types import TransportData, TransportType
from sandbox.sandbox import Sandbox
from sandbox.sandbox_config_parser import SandboxConfigManager


def main() -> None:
    try:
        parser = argparse.ArgumentParser()
        parser.add_argument(
            "sandbox_config_file",
            nargs="?",
            default="sandbox_template.json")

        parser.add_argument(
            "--mcp-stdio",
            help="Command to launch an MCP server over stdio")
        parser.add_argument("--mcp-server", help="Takes the server URL string")
        args = parser.parse_intermixed_args()

        if args.mcp_stdio:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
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
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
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
            sandbox.restrict_env = sandbox._create_restricted_env()
            sandbox.secure_env = sandbox.restrict_env.copy()
            sandbox.interactive()
    except MCPError as e:
        print(f"[SERVER ERROR] {e}")
    except (SandboxConfigError, BaseException) as e:
        print(f"[ERROR]: {e}")
