<<<<<<< HEAD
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
=======

from fastmcp import FastMCP

from sandbox.models import TransportType


class McpHost:

    def __init__(self, transport_type: TransportType):
        # to do the tranport depending on the transport type
        self.server = FastMCP("MCP Server")
        self.server.add_tool(self.run_tests)
        self.server.add_tool(self.greets)
        self.server.run()
        # return a total list of the tools to the sandbox
        # add all tools and then run the mcp server
>>>>>>> M4

    def run_tests(self, code: str, test_list: list[str]) -> str:
        """Executes given code against provided assertions.

        Args:
            code (str): The Python source code to execute.
            test_list (list[str]): List of assertion strings to evaluate.

        Returns:
            bool: True if all assertions pass. False if any assertion fails.
        """
<<<<<<< HEAD
        env = {}
=======
        env: dict[str, str] = {}
>>>>>>> M4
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

<<<<<<< HEAD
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
=======

if __name__ == "__main__":
    # to see how to launch from user with http, know how to it but
    # idk which command to do
    McpHost(TransportType.STDIO)
>>>>>>> M4
