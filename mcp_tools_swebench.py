import argparse
import os
import subprocess
import sys
from typing import Any

from fastmcp import FastMCP

MAX_LINE_LEN = 150
MAX_N_LINE_RESULT = 200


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
        self.server.add_tool(self.get_patch)
        self.server.add_tool(self.run_command)

    @staticmethod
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

    def _get_run_parameter(self) -> dict[str, Any]:
        return {
            "text": True,
            "capture_output": True,
            "shell": False,
            "check": False,
            "timeout": 30,
            "cwd": self.root,
            "encoding": "utf-8"
        }

    def run(self, port: int) -> None:
        if port < -1:
            raise ValueError(f"Invalid port number: {port}")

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
        except Exception as e:
            return str(e)

    def edit_file(self, filepath: str, old_str: str, new_str: str) -> str:
        """Replace an exact string in a file with a new string."""
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            content = content.replace(old_str, new_str, 1)

            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
            return "SUCCESS"
        except Exception as e:
            return str(e)

    def list_files(self, directory: str, pattern: str) -> str:
        """List files in a directory matching a given pattern."""
        cmd = ["ls", directory, pattern]
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                check=True,
                shell=False,
                text=True,
            )
            return proc.stdout.strip()
        except Exception as e:
            return str(e)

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
            process = subprocess.run(cmd, **self._get_run_parameter())

        except subprocess.TimeoutExpired:
            return "Search error: timeout, refine your pattern or file_pattern"
        except FileNotFoundError:
            return "Search error: docker or rg not found"

        match process.returncode:
            case 0:
                return self._format_output(process.stdout)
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
            process = subprocess.run(cmd, **self._get_run_parameter())

        except subprocess.TimeoutExpired:
            return "Search error: timeout"
        except FileNotFoundError:
            return "Search error: docker not found on host"

        match process.returncode:
            case 0:
                definition_prefix = f"{filepath}:{line}:"
                lines = [
                    ln
                    for ln in process.stdout.splitlines()
                    if not ln.startswith(definition_prefix)
                ]
                return self._format_output("\n".join(lines))
            case 1:
                return "No matches found"
            case 2:
                return f"Search error: {process.stderr}"
            case _:
                err = process.stderr.strip() or "no error message"
                return f"Search error (code {process.returncode}): {err}"

    def run_tests(self) -> str:
        """Execute the evaluation script."""
        cmd = ["bash", "/tmp/eval.sh"]

        try:
            process = subprocess.run(cmd, **self._get_run_parameter())
            return (
                f"Exit code: {process.returncode}\n\n"
                f"STDOUT:\n{process.stdout}\n\n"
                f"STDERR:\n{process.stderr}"
            )
        except subprocess.TimeoutExpired:
            return "Search error: timeout"

    def get_patch(self) -> str:
        """
        Retrieve the unified git diff of all changes made to the repository,
        depending on the implementation.
        """
        cmd = ["git", "--no-pager", "diff"]
        try:
            process = subprocess.run(cmd, **self._get_run_parameter())

        except subprocess.TimeoutExpired:
            return "GetPatchError: timeout"
        except FileNotFoundError:
            return "GetPatchError: no current directory"

        match process.returncode:
            case 0:
                return process.stdout
            case 1:
                return "No matches found"
            case 2:
                return f"GetPatchError: {process.stderr}"
            case _:
                err = process.stderr.strip() or "no error message"
                return f"GetPatchError (code {process.returncode}): {err}"

    def run_command(self, command: str, workdir: str) -> str:
        """
        Execute a shell command in the specified working directory.
        Returns the command’s stdout, stderr, and exit code.
        """
        cmd = [command, workdir]
        output = {"stdout": '', "stderr": '', "returncode": ''}

        try:
            process = subprocess.run(cmd, **self._get_run_parameter())

        except subprocess.TimeoutExpired:
            output["stderr"] = "Search error: timeout"
            output["returncode"] = '2'
            return str(output)

        output["stdout"] = process.stdout
        output["stderr"] = process.stderr
        output["returncode"] = process.returncode

        return str(output)


if __name__ == "__main__":
    # g = list_files("", "")
    # print(g)
    # a = edit_file("test.txt", "mboutteeeeew", "sandbox")
    # print(a)
    # a = read_file("pyproject.toml", 0, 10)
    # print(a)

    parser = argparse.ArgumentParser(description="Run the MCP Host server.")
    parser.add_argument("--port", type=int, help="where it will be exposed on")
    args = parser.parse_args()

    try:
        if args.port is None:
            MCPServer().run(-1)
        else:
            MCPServer().run(args.port)

    except KeyboardInterrupt:
        print("[INFO]: KeyboardInterrupt", file=sys.stderr)
    except Exception as e:
        print(f"[ERROR]: {e}", file=sys.stderr)
