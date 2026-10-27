
import argparse

from parsers.sandbox_config_parser import load_sandbox_config_from_json
from sandbox.sandbox import Sandbox


def main() -> None:
    parser = argparse.ArgumentParser()

    parser.add_argument("mcp-stdio")
    parser.add_argument("mcp-server")
    parser.add_argument()
    sand_config = load_sandbox_config_from_json("configs/sandbox_config.json")
    s = Sandbox(sand_config)
    s.interactive()


if __name__ == "__main__":
    main()
