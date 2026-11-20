import argparse
import os
import subprocess
import sys

from fastmcp import FastMCP

MAX_LINE_LEN = 150
MAX_N_LINE_RESULT = 200
RUN_PARAMETER = {
    "text": True,
    "capture_output": True,
    "shell": True,
    "timeout": 30
}

def _format_output(output: str) -> str:
    lines: list[str] = []

    for line in output.splitlines():
        parts = line.split(":", 2)
        if len(parts) != 3:
            continue

        if len(lines) == MAX_N_LINE_RESULT:
            lines.append(
                f"... truncated at {MAX_N_LINE_RESULT} matches, "
                "refine your pattern or file_pattern"
            )
            break

        path, num, content = parts
        text = content.strip()

        if len(text) > MAX_LINE_LEN:
            text = text[:MAX_LINE_LEN] + "..."

        lines.append(f"{path}:{num} {text}")

    return "\n".join(lines) or "No matches found"


class MCPServer:
    def __init__(self) -> None:
        self.server = FastMCP("MCP Server")

        testbed = os.environ.get("TESTBED_PATH")
        if not testbed:
            raise RuntimeError("TESTBED_PATH environment variable is not set")
        self.root = testbed

        self.server.add_tool(self.read_file)
        self.server.add_tool(self.edit_file)
        self.server.add_tool(self.list_files)
        self.server.add_tool(self.search_code)
        self.server.add_tool(self.search_function_or_class_definition_in_code)
        self.server.add_tool(self.find_references)
        self.server.add_tool(self.run_tests)
        self.server.add_tool(self.run_command)

    def run(self, port: int) -> None:
        if port == -1:
            self.server.run()
        else:
            self.server.run(transport="http", port=port)

    def read_file(self, filepath: str, start_line: int, end_line: int) -> str:
        """
        Read the content of a file with line numbers.
        The output format must be similar to cat -n:
        <line_number>: <line_content>
        <line_number>: <line_content>
        ...
        """
        try:
            proc = subprocess.run(
                f"cat -n {filepath}",
                capture_output=True,
                check=True,
                shell=True,
                text=True,
            )
            temp = proc.stdout.split("\n")[start_line:end_line]
            output: str = ""
            for elt in temp:
                output += elt + "\n"
            return output
        except BaseException as e:
            return str(e)

    def edit_file(self, filepath: str, old_str: str, new_str: str) -> str:
        """Replace an exact string in a file with a new string."""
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
        """List files in a directory matching a given pattern."""
        try:
            proc = subprocess.run(
                f"ls {directory} {pattern}",
                capture_output=True,
                check=True,
                shell=True,
                text=True,
            )
            return proc.stdout.strip()
        except BaseException as e:
            return str(e)

# def search_code(pattern, file_pattern):

# def search_function_or_class_definition_in_code(name):

# def find_references(name, filepath, line):
    def search_code(self, pattern: str, file_pattern: str = "*") -> str:
        cmd = [
            "rg",
            "--no-heading",
            "--color=never",
            "--line-number",
            f"--regexp={pattern}",
            f"--glob={file_pattern}",
            self.root,
        ]

        try:
            process = subprocess.run(cmd, check=False, **RUN_PARAMETER)

        except subprocess.TimeoutExpired:
            return "Search error: timeout, refine your pattern or file_pattern"
        except FileNotFoundError:
            return "Search error: docker or rg not found"

        match process.returncode:
            case 0:
                return _format_output(process.stdout)
            case 1:
                return "No matches found"
            case 2:
                return f"Search error: {process.stderr}"
            case _:
                err = process.stderr.strip() or "no error message"
                return f"Search error (code {process.returncode}): {err}"

    def search_function_or_class_definition_in_code(self, name: str) -> str:
        if not name.isidentifier():
            return "Search error: name must be a valid Python identifier"

        regex = rf"^\s*(async\s+def|def|class)\s+{name}\b"
        return self.search_code(regex, "*.py")

    def find_references(self, name: str, filepath: str, line: int) -> str:
        if not name.isidentifier():
            return "Search error: name must be a valid Python identifier"
        if line < 1:
            return "Search error: line must be a positive integer"

        cmd = [
            "rg",
            "--no-heading",
            "--color=never",
            "--line-number",
            "--fixed-strings",  # literal search, not a regex
            "--word-regexp",  # whole word, like \bword\b
            "--glob=*.py",
            f"--regexp={name}",
            self.root,
        ]

        try:
            process = subprocess.run(cmd, check=False, **RUN_PARAMETER)

        except subprocess.TimeoutExpired:
            return "Search error: timeout"
        except FileNotFoundError:
            return "Search error: docker not found on host"

        match process.returncode:
            case 0:
                definition_prefix = f"{filepath}:{line}:"
                lines = [
                    l
                    for l in process.stdout.splitlines()
                    if not l.startswith(definition_prefix)
                ]
                return _format_output("\n".join(lines))
            case 1:
                return "No matches found"
            case 2:
                return f"Search error: {process.stderr}"
            case _:
                err = process.stderr.strip() or "no error message"
                return f"Search error (code {process.returncode}): {err}"

    def run_tests(self) -> str:
        """Execute the evaluation script."""

    def get_patch(self) -> str:
        """
        Retrieve the unified git diff of all changes made to the repository,
        depending on the implementation.
        """
        cmd = "git --no-pager diff ."
        try:
            process = subprocess.run(cmd, check=False, **RUN_PARAMETER)

        except subprocess.TimeoutExpired:
            return "Search error: timeout"

        match process.returncode:
            case 0:
                return process.stdout
            case 1:
                return "No matches found"
            case 2:
                return f"Search error: {process.stderr}"
            case _:
                err = process.stderr.strip() or "no error message"
                return f"Search error (code {process.returncode}): {err}"

    def run_command(self, command: str, workdir: str) -> tuple[str, str, int]:
        """
        Execute a shell command in the specified working directory.
        Returns the command’s stdout, stderr, and exit code.
        """
        cmd = [command, workdir]
        try:
            process = subprocess.run(cmd, check=False, **RUN_PARAMETER)

        except subprocess.TimeoutExpired:
            return '', "Search error: timeout", 2

        return process.stdout, process.stderr, process.returncode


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
            MCPServer().run(-1)
        else:
            if args.port < 0:
                print("What are you trying to do")
                sys.exit()
            MCPServer(args.port)
    except KeyboardInterrupt:
        print("[INFO]: KeyboardInterrupt")
    except BaseException as e:
        print(f"[ERROR]: {e}")
