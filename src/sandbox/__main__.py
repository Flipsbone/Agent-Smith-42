
import argparse

from src.parsers.sandbox_config_parser import load_sandbox_config
from src.sandbox.sandbox import Sandbox


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument("sandbox_config_file", nargs="?", default='')

    parser.add_argument("--mcp-stdio", type=str)

    parser.add_argument("--mcp-server", type=str)

    args = parser.parse_intermixed_args()  # to get sandbox config anywhere

    sand_config = load_sandbox_config(args.sandbox_config_file)
    sandbox = Sandbox(sand_config)

    if args.mcp_stdio:
        pass
    elif args.mcp_server:
        pass
    else:
        sandbox.interactive()


if __name__ == "__main__":
    main()
