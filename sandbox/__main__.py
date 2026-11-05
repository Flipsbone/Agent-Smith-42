import argparse
from student.src.parsers import (
    SandboxConfigManager,
)
from sandbox.sandbox import Sandbox


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument("sandbox_config_file", nargs="?")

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
