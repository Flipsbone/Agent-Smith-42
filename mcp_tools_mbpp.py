import argparse
import json
import subprocess
import sys

from fastmcp import FastMCP


class MCPServer:

    def __init__(self, port: int):
        self.server = FastMCP("MCP Server")
        self.server.add_tool(self.run_tests)

        if port == -1:
            self.server.run()
        else:
            self.server.run(transport="http", port=port)

    def run_tests(self, code: str, test_list: list[str]) -> str:
        """Executes a list of test cases against the provided Python code.
        Appends each test to the code and runs it in an isolated subprocess
        with a 5-second timeout, stopping at the first failure.

        Args:
            code: The python function you created in str.
            test_list: A list of test statements or assertions to evaluate.

        Returns:
            "[ALL ASSERTS PASSED SUCESS]" if all tests pass. Otherwise,
            returns the standard error output (with the failing test appended
            for AssertionError) or a timeout message.
        """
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
        output = {}
        output["output"] = "[ALL ASSERTS PASSED SUCESS]"
        output["success"] = "True"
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
