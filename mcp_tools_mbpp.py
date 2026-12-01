import argparse
import json
import platform
import subprocess
import sys

from fastmcp import FastMCP


class MCPServer:

    def __init__(self, port: int) -> None:
        self.server = FastMCP("MCP Server")
        self.server.add_tool(self.run_tests)
        self.server.resource("mbpp://environment")(self.mbpp_environment)
        self.server.prompt()(self.prompting)

        if port == -1:
            self.server.run()
        else:
            self.server.run(transport="http", port=port)

    def mbpp_environment(self) -> str:
        """Return the active Python version."""
        return f"## Environment: Python {platform.python_version()}"

    def prompting(self, data: str) -> str:
        """Here is a docstring for a prompt function"""
        return f"Here is a prompt with {data}"

    def run_tests(self, code: str, test_list: list[str]) -> str:
        """Runs Python test assertions
        against the python source code you produced.
           Stops at the first error or failure.

           Args:
               code: Complete Python source code to test.
               test_list: List of Python assert strings:
                    (e.g., ["assert fn(1) == 2"]).

           Returns:
               JSON string with keys "output" and "success" (True or False):
               - Success: '{
               "output": "[ALL ASSERTS PASSED SUCESS]",
               "success": True
               }'
               - Failure: '{
               "output": "<stderr/timeout message>",
               "success": False}' (appends failing assert on AssertionError).
        """
        output: dict[str, str | bool] = {}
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
                output["success"] = False
                if "AssertionError" in e.stderr:
                    output["output"] = str(e.stderr.strip() + "\n" + test)
                else:
                    output["output"] = str(e.stderr.strip())
                output_str = json.dumps(output)
                return output_str
            except subprocess.TimeoutExpired as e:
                output = {}
                output["success"] = False
                output["output"] = str(f"Timeout: {e.timeout} seconds")
                output_str = json.dumps(output)
                return output_str

        output["output"] = "[ALL ASSERTS PASSED SUCESS]"
        output["success"] = True
        output_str = json.dumps(output)
        return output_str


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
            MCPServer(-1)
        else:
            if args.port < 0:
                print("What are you trying to do")
                sys.exit()
            MCPServer(args.port)
    except KeyboardInterrupt:
        print("[INFO]: KeyboardInterrupt")
    except BaseException as e:
        print(f"[ERROR]: {e}")
