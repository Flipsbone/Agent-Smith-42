import argparse
# import asyncio

from sandbox.sandbox import Sandbox
# from sandbox.models import TransportType
from sandbox.sandbox_config_parser import SandboxConfigManager
# from mcp_serveur import MCPStdioClient  # adapt when server will be creat


def main() -> None:
    parser = argparse.ArgumentParser()

    # loop = asyncio.new_event_loop()
    # asyncio.set_event_loop(loop)

    parser.add_argument(
        "sandbox_config_file",
        nargs="?",
        default="configs/sandbox_template.json")

    parser.add_argument(
        "--mcp-stdio",
        choices=[
            "python mcp_tools_mbpp.py",
            "python mcp_tools_swebench.py"
        ]
    )

    parser.add_argument("--mcp-server")

    args = parser.parse_intermixed_args()  # to get sandbox config anywhere
    # to define transport_type
    # transport = TransportType.STDIO
    config_manager = SandboxConfigManager(args.sandbox_config_file)
    sandbox_config = config_manager.get_config()

    sandbox = Sandbox(sandbox_config)
    # asyncio.run(sandbox.setup(transport))
    # loop.run_until_complete(sandbox.setup(transport))

    if args.mcp_stdio or args.mcp_server:
        pass
        # mcp_client = MCPStdioClient(args.mcp_stdio)
        # try:
        #     sandbox.retrieve_tools(mcp_client)
        #     sandbox.interactive()
        # finally:
        #     mcp_client.close()
    else:
        sandbox.interactive()


if __name__ == "__main__":
    main()
