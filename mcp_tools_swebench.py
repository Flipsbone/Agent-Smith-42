import argparse
import subprocess
import sys

from fastmcp import FastMCP


class McpHost:
    def __init__(self, port: int):
        self.server = FastMCP("MCP Server")
        self.server.add_tool(self.read_file)
        self.server.add_tool(self.edit_file)
        self.server.add_tool(self.list_files)
        if port == -1:
            self.server.run()
        else:
            self.server.run(transport="http", port=port)

    def read_file(self, filepath: str, start_line: int, end_line: int) -> str:
        try:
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
        except BaseException as e:
            return str(e)

    def edit_file(self, filepath: str, old_str: str, new_str: str) -> str:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            content = content.replace(old_str, new_str, 1)

            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
            return "SUCESS"
        except BaseException as e:
            return str(e)

    def list_files(self, directory: str, pattern: str) -> str:
        try:
            proc = subprocess.run(
                f"ls {directory} {pattern}",
                capture_output=True,
                check=True,
                shell=True,
                text=True
            )
            return proc.stdout.strip()
        except BaseException as e:
            return str(e)

# def search_code(pattern, file_pattern):

# def search_function_or_class_definition_in_code(name):

# def find_references(name, filepath, line):


if __name__ == "__main__":
    # g = list_files("", "")
    # print(g)
    # a = edit_file("test.txt", "mboutteeeeew", "sandbox")
    # print(a)
    # a = read_file("pyproject.toml", 0, 10)
    # print(a)

    parser = argparse.ArgumentParser(description="Run the MCP Host server.")
    parser.add_argument(
        "--port", type=int, help="Port you want the server to be exposed on"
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
