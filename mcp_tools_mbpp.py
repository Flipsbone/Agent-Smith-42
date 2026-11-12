import argparse
import sys

from fastmcp import FastMCP


class McpHost:

    def __init__(self, port: int):
        self.server = FastMCP("MCP Server")
        self.server.add_tool(self.run_tests)
        self.server.add_tool(self.greets)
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
            bool: True if all assertions pass. False if any assertion fails.
        """
        env = {}
        try:
            exec(code, env)
        except Exception:
            return "False"
        try:
            for test in test_list:
                exec(test, env)
        except Exception:
            return "False"
        return "True"

    def greets(self, name: str) -> str:
        return f"Hello {name}"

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

# print(greets("bcondemax"))