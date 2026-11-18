import argparse
import sys

from fastmcp import FastMCP
import subprocess



class McpHost:
    def __init__(self, port: int):
        self.server = FastMCP("MCP Server")
        self.server.add_tool(self.read_file)
        if port == -1:
            self.server.run()
        else:
            self.server.run(transport="http", port=port)

    def read_file(self, filepath: str, start_line: int, end_line: int) -> str:
        proc = subprocess.run(
            f"cat -n {filepath}",
            capture_output=True,
            check=True,
            shell=True,
            text=True
        )
        temp = proc.stdout.split("\n")[start_line:end_line]
        output: str = ""
        for elt in temp:
            output += elt + "\n"
        return output

# def edit_file(filepath, old_str: str, new_str: str):
#     with open(filepath, "w") as f:
#         # f.write("Hello there")
#         print(f.write_through)


if __name__ == "__main__":
    edit_file("test.txt", "", "")
    # a = read_file("pyproject.toml", 0, 10)
    # print(a)
    # parser = argparse.ArgumentParser(description="Run the MCP Host server.")
    # parser.add_argument(
    #     "--port", type=int, help="Port you want the server to be exposed on"
    # )
    # args = parser.parse_args()
    # try:
    #     if args.port is None:
    #         McpHost(-1)
    #     else:
    #         if args.port < 0:
    #             print("What are you trying to do")
    #             sys.exit()
    #         McpHost(args.port)
    # except KeyboardInterrupt:
    #     print("[INFO]: KeyboardInterrupt")
    # except BaseException as e:
    #     print(f"[ERROR]: {e}")
