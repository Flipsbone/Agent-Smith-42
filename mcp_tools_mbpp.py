import argparse
import subprocess
import sys
import json
import traceback
from fastmcp import FastMCP


class McpHost:

    def __init__(self, port: int):
        self.server = FastMCP("MCP Server")
        # self.server.add_tool(self.run_tests)
        self.server.add_tool(self.run_tests)

        if port == -1:
            self.server.run()
        else:
            self.server.run(transport="http", port=port)

    def run_tests(self, code: str, test_list: list[str]) -> str:

        for test in test_list:
            new_code = f"{code}\n\n{test}"

            try:
                subprocess.run(
                    [sys.executable, "-c", new_code],
                    check=True,
                    text=True,
                    timeout=5,
                    capture_output=True
                )
            except subprocess.CalledProcessError as e:
                if "AssertionError" in e.stderr:
                    return str(e.stderr.strip() + "\n" + test)
                else:
                    return str(e.stderr.strip())
            except subprocess.TimeoutExpired as e:
                return str(f"Timeout: {e.timeout} seconds")
        return "True"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the MCP Host server.")
    parser.add_argument(
        "--port",
        type=int,
        help="Port you want the server to be exposed on"
    )
    args = parser.parse_args()
    try:
        if args.port is None:
            McpHost(-1)
        else:
            if args.port < 0:
                print("What are you trying to do")
                sys.exit()
            McpHost(args.port)
    except KeyboardInterrupt:
        print("[INFO]: KeyboardInterrupt")
    except BaseException as e:
        print(f"[ERROR]: {e}")
