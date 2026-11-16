import argparse
import sys
import json
import traceback
from typing import Any
from fastmcp import FastMCP


class McpHost:

    def __init__(self, port: int):
        self.server = FastMCP("MCP Server")
        self.server.add_tool(self.run_tests)
        if port == -1:
            self.server.run()
        else:
            self.server.run(transport="http", port=port)

    def run_tests(self, code: str, test_list: list[str]) -> str:
        """Executes given code against provided assertions.

        Args:
            code (str): The Python source code to execute.
            test_list (list[str]): List of assertion strings to evaluate.

        Returns:
            str: A JSON string containing:
                - success (bool): True if all assertions pass, False otherwise.
                - output (str | dict[str, str]): A success message, or a dict
                  with 'test' (the failed assertion) and 'error' (the formatted
                  traceback) if an exception occurs.
        """
        env: dict[str, Any] = {}
        current_test: str = ""

        try:
            exec(code, env)
            for test in test_list:
                current_test = test
                exec(test, env)

        except Exception:
            return json.dumps({
                "success": False,
                "output": {
                    "test": current_test,
                    "error": traceback.format_exc(limit=-3).strip(),
                },
            })

        return json.dumps({
            "success": True,
            "output": "All assertions passed.",
        })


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
