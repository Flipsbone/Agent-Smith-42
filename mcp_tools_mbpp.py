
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

    def run_tests(self, code: str, test_list: list[str]) -> str:
        """Executes given code against provided assertions.

        Args:
            code (str): The Python source code to execute.
            test_list (list[str]): List of assertion strings to evaluate.

        Returns:
            bool: True if all assertions pass. False if any assertion fails.
        """
        env: dict[str, str] = {}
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
    # to see how to launch from user with http, know how to it but
    # idk which command to do
    McpHost(TransportType.STDIO)
