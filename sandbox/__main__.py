import argparse
import boot
from sandbox import Sandbox
from src.parsers import (
    SandboxConfigManager,
)


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "sandbox_config_file",
        nargs="?",
        default="configs/sandbox_template.json")

    parser.add_argument("--mcp-stdio")

    parser.add_argument("--mcp-server")

    args = parser.parse_intermixed_args()  # to get sandbox config anywhere

    config_manager = SandboxConfigManager(args.sandbox_config_file)
    sandbox_config = config_manager.get_config()
    sandbox = Sandbox(sandbox_config)

    if args.mcp_stdio:
        pass
    elif args.mcp_server:
        pass
    else:
        sandbox.interactive()


if __name__ == "__main__":
    main()
