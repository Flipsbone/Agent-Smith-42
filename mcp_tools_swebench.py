import argparse
import re
import subprocess
import sys

from fastmcp import FastMCP, @mcp.tool


MAX_LINE_LEN = 150
MAX_N_LINE_RESULT = 200


def _format_output(output: str) -> str:
    lines: list[str] = []

    for line in output.splitlines():        
        parts = line.split(':', 2)
        if len(parts) != 3:
            continue

        if len(lines) == MAX_N_LINE_RESULT:
            lines.append(f"... truncated at {MAX_N_LINE_RESULT} matches, "
                         "refine your pattern or file_pattern")
            break

        path, num, content = parts
        text = content.strip()

        if len(text) > MAX_LINE_LEN:
            text = text[:MAX_LINE_LEN] + '...'

        lines.append(f"{path}:{num} {text}")

    return '\n'.join(lines) or "No matches found"


class MCPServer:
    def __init__(self, container_id: str, root: str) -> None:
        self.server = FastMCP("MCP Server")
        self.container_id = container_id
        self.root = root

        self.server.add_tool(self.read_file)
        self.server.add_tool(self.edit_file)
        self.server.add_tool(self.list_files)
        self.server.add_tool(self.search_code)
        self.server.add_tool(self.search_function_or_class_definition_in_code)
        self.server.add_tool(self.find_references)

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
                text=True
            )
            return proc.stdout.strip()
        except BaseException as e:
            return str(e)

    def search_code(self, pattern: str, file_pattern: str = "*") -> str:
        """
        Search the codebase for lines matching a regex (grep-like).
    
        Args:
            pattern: Case-sensitive regex, e.g. "def \\w+_handler". Avoid
                engine-specific features (lookaheads, backreferences).
            file_pattern: Glob (not a regex) to filter files, e.g. "*.py" or
                "src/**/*.ts". Defaults to "*" (all files).
    
        Returns:
            One match per line:
                /absolute/path_to_file.py:<line_number> <line_content>
            Lines are cut at 150 characters and output at 200 matches (a final
            line then asks you to refine the search).
            Returns "No matches found" or "Search error: ..." otherwise.
            Gitignored, hidden and binary files are skipped.
        """
        cmd = [
            "docker", "exec", self.container_id,
            "rg", "--no-heading", "--color=never", "--line-number",# for format
            f"--regexp={pattern}", f"--glob={file_pattern}",
            self.root
        ]
  
        try:
            result = subprocess.run(
                args=cmd,
                check=False,
                capture_output=True,
                text=True,
                timeout=30
            )

            match result.returncode:
                case 0:
                    return _format_output(result.stdout)
                case 1:
                    return "No matches found"
                case 2:
                    return f"Search error: {result.stderr}"
                case _:
                    err = result.stderr.strip() or "no error message"
                    return f"Search error (code {result.returncode}): {err}"

        except subprocess.TimeoutExpired:
            return "Search error: timeout, refine your pattern or file_pattern"
        except FileNotFoundError:
            return "Search error: docker or rg not found"

    def search_function_or_class_definition_in_code(self, name: str) -> str:
        """
        Find where a Python function, method or class is defined.
        
        Args:
            name: Exact name (no parentheses or module path), e.g. "parse_config".
        
        Returns:
            Same format as search_code. Only `def`, `async def` and `class`
            lines in .py files are matched: use search_code to find usages,
            imports, or assignments such as `name = lambda ...`.
        """
        if not name.isidentifier():
            return "Search error: name must be a valid Python identifier"

        regex = rf"^\s*(async\s+def|def|class)\s+{name}\b"
        return self.search_code(regex, "*.py")

    def find_references(self, name: str, filepath: str, line: int) -> str:
        """
        Find usages of a Python function or class by name (grep-like, approximate).
    
        Args:
            name: Exact symbol name, e.g. "parse_config" (no parentheses or
                module path).
            filepath: Absolute path of the file where the symbol is defined, as
                returned by search_function_or_class_definition_in_code.
            line: 1-based line number of that definition.
    
        Returns:
            One match per line:
                /absolute/path_to_file.py:<line_number> <line_content>
            The definition line itself is excluded. Only .py files are searched,
            and matching is textual: homonyms, comments and strings may appear.
            Lines are cut at 150 characters and output at 200 matches.
            Returns "No matches found" or "Search error: ..." otherwise.
        """
        if not name.isidentifier():
            return "Search error: name must be a valid Python identifier"
        if line < 1:
            return f"Search error: line must be a positive integer, got {line}"
    
        cmd = [
            "docker", "exec", self.container_id, "rg",
            "--no-heading", "--color=never", "--line-number",
            "--fixed-strings",  # literal search, not a regex
            "--word-regexp",    # whole word, like \bword\b
            "--glob=*.py", f"--regexp={name}",
            self.root,
        ]
    
        try:
            result = subprocess.run(
                cmd, check=False, capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            return "Search error: timeout"
        except FileNotFoundError:
            return "Search error: docker not found on host"
    
        match result.returncode:
            case 0:
                definition_prefix = f"{filepath}:{line}:"
                lines = [
                    l for l in result.stdout.splitlines()
                    if not l.startswith(definition_prefix)
                ]
                return _format_output("\n".join(lines))
            case 1:
                return "No matches found"
            case _:
                err = result.stderr.strip() or "no error message"
                return f"Search error (code {result.returncode}): {err}"

    def run_tests(self) -> str:
        """Execute the evaluation script."""
        ...

    def get_patch(self) -> str:
        """
        Retrieve the unified git diff of all changes made to the repository, 
        depending on the implementation.
        """
        ...

    def run_command(self, command, workdir) -> str:
        """
        Execute a shell command in the specified working directory.
        Returns the command’s stdout, stderr, and exit code.
        """
        ...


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
