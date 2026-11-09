import argparse
from sandbox.sandbox import Sandbox
from sandbox.sandbox_config_parser import SandboxConfigManager
# from mcp_serveur import MCPStdioClient  # adapt when server will be creat


def main() -> None:
    parser = argparse.ArgumentParser()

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

    config_manager = SandboxConfigManager(args.sandbox_config_file)
    sandbox_config = config_manager.get_config()
    sandbox = Sandbox(sandbox_config)

    if args.mcp_stdio:
        print("uncomment")
        # mcp_client = MCPStdioClient(args.mcp_stdio)
        # try:
        #     sandbox.retrieve_tools(mcp_client)
        #     sandbox.interactive()
        # finally:
        #     mcp_client.close()
    elif args.mcp_server:
        pass
    else:
        sandbox.interactive()


if __name__ == "__main__":
    main()
