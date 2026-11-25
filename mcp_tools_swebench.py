import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from fastmcp import FastMCP

MAX_LINE_LEN = 150
N_MAX_LINE = 200
MAX_READ_LINES = 500
MAX_OUTPUT_CHARS = 20_000

SEARCH_TIMEOUT = 30
COMMAND_TIMEOUT = 120
TEST_TIMEOUT = 300

EVAL_SCRIPT = "/tmp/eval.sh"
GIT_DIFF_CMD = ["git", "-c", "core.fileMode=false", "--no-pager", "diff"]


class MCPServer:
    def __init__(self) -> None:
        # testbed = os.environ.get(".")
        # if not testbed:
        #     raise RuntimeError("TESTBED_PATH environment variable is not set")
        self.root = str(Path(".").resolve())

        self.server = FastMCP("MCP Server")
        self.server.add_tool(self.read_file)
        self.server.add_tool(self.edit_file)
        self.server.add_tool(self.list_files)
        self.server.add_tool(self.search_code)
        self.server.add_tool(self.search_function_or_class_definition_in_code)
        self.server.add_tool(self.find_references)
        self.server.add_tool(self.run_tests)
        self.server.add_tool(self.get_patch)
        self.server.add_tool(self.run_command)
        self.server.add_tool(self.list_files2)

    def _get_absolute_path(self, path: str) -> Path:
        """Resolve a tool argument to an absolute path."""
        p = Path(path)
        return Path(self.root)

    def _run(
        self,
        cmd: list[str],
        *,
        cwd: str | None = None,
        timeout: int = SEARCH_TIMEOUT,
    ) -> subprocess.CompletedProcess[str]:
        """Run a subprocess."""
        return subprocess.run(
            cmd,
            cwd=cwd or self.root,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            shell=False,
        )

    @staticmethod
    def _tail(text: str, limit: int = MAX_OUTPUT_CHARS) -> str:
        """Keep the end of long outputs and say so explicitly."""
        if len(text) <= limit:
            return text
        return (
            f"... (truncated, showing the last {limit} characters)\n"
            f"{text[-limit:]}"
        )

    @staticmethod
    def _format_matches(lines: list[str]) -> str:
        """Format rg output as '<absolute_path>:<line> <content>'."""
        output: list[str] = []

        for line in lines:
            parts = line.split(":", 2)
            if len(parts) != 3:
                continue
            if len(output) == N_MAX_LINE:
                output.append(
                    f"... truncated at {N_MAX_LINE} matches, refine your query"
                )
                break
            path, num, content = parts
            text = content.strip()
            if len(text) > MAX_LINE_LEN:
                text = text[:MAX_LINE_LEN] + "..."
            output.append(f"{path}:{num} {text}")

        return "\n".join(output) or "No matches found"

    def _rg(self, *args: str, exclude_prefix: str | None = None) -> str:
        """Run ripgrep on the repository and format the matches."""
        cmd = [
            "rg",
            "--no-heading",
            "--color=never",
            "--line-number",
            *args,
            self.root,
        ]

        try:
            proc = self._run(cmd)
        except subprocess.TimeoutExpired:
            return "SearchError: timeout, refine your pattern or file_pattern"
        except OSError as e:
            return f"SearchError: {e}"

        if proc.returncode == 1:
            return "No matches found"
        if proc.returncode != 0:
            err = proc.stderr.strip() or "no error message"
            return f"SearchError (code {proc.returncode}): {err}"

        lines = proc.stdout.splitlines()
        if exclude_prefix:
            lines = [ln for ln in lines if not ln.startswith(exclude_prefix)]
        return self._format_matches(lines)

    def run(self, port: int | None = None) -> None:
        if port is None:
            self.server.run()
        else:
            self.server.run(transport="http", port=port)

# ================================================================================

    # def read_file(
    #     self,
    #     filepath: str,
    #     start_line: int = 1,
    #     end_line: int | None = None,
    # ) -> str:
    #     """Read a file and return it with line numbers.

    #     Args:
    #         filepath: Absolute path, or path relative to the repo root.
    #         start_line: First line to read (1-indexed, inclusive).
    #         end_line: Last line to read (inclusive). Defaults to the end
    #             of the file.

    #     Returns:
    #         Lines formatted as "<line_number>: <line_content>".
    #         At most 500 lines are returned per call; a message tells how
    #         to continue.
    #     """
    #     try:
    #         text = self._get_absolute_path(filepath).read_text(
    #             encoding="utf-8", errors="replace"
    #         )
    #     except OSError as e:
    #         return f"ReadFileError: {e}"
    #     lines = text.splitlines()

    #     start = max(start_line, 1)
    #     if start > len(lines):
    #         return (
    #             f"ReadFileError: start_line {start} is beyond "
    #             f"end of file ({len(lines)} lines)"
    #         )
    #     end = min(end_line or len(lines), len(lines))
    #     if end < start:
    #         return (
    #             f"ReadFileError: end_line {end} is before start_line {start}"
    #         )

    #     last = min(end, start + MAX_READ_LINES - 1)
    #     numbered = (f"{i}: {lines[i - 1]}" for i in range(start, last + 1))
    #     out = "\n".join(numbered)
    #     if last < end:
    #         out += (
    #             f"\n... truncated: showing lines {start}-{last} "
    #             f"of {len(lines)}, call again with start_line={last + 1}"
    #         )
    #     return out

    # def edit_file(self, filepath: str, old_str: str, new_str: str) -> str:
    #     """Replace the first exact occurrence of old_str with new_str.

    #     Args:
    #         filepath: Absolute path, or path relative to the repo root.
    #         old_str: Exact text to replace (whitespace included).
    #         new_str: Replacement text.

    #     Returns:
    #         A confirmation, with a warning if several occurrences were
    #         found or if the edit introduced a Python syntax error.
    #     """
    #     path = self._get_absolute_path(filepath)
    #     try:
    #         with open(path, "r", encoding="utf-8", newline="") as f:
    #             content = f.read()
    #     except (OSError, UnicodeDecodeError) as e:
    #         return f"EditFileError: {e}"

    #     count = content.count(old_str) if old_str else 0
    #     if count == 0:
    #         return f"EditFileError: old_str has not been found in {filepath}"

    #     new_content = content.replace(old_str, new_str, 1)
    #     try:
    #         with open(path, "w", encoding="utf-8", newline="") as f:
    #             f.write(new_content)
    #     except OSError as e:
    #         return f"EditFileError: {e}"

    #     msg = f"edit_file: old_str has been replaced by new_str in {filepath}"
    #     if count > 1:
    #         msg += (
    #             f"\nWARNING: {count} occurrences found, "
    #             "only the first was replaced"
    #         )
    #     if path.suffix == ".py":
    #         try:
    #             ast.parse(new_content)
    #         except SyntaxError as e:
    #             msg += (
    #                 "\nWARNING: this edit introduced a syntax error: "
    #                 f"{e.msg} (line {e.lineno})"
    #             )
    #     return msg

    def list_files2(self, directory: str = ".", pattern: str = "*") -> str:
        """List files and directories matching a glob pattern.

        Args:
            directory: Absolute path, or path relative to the repo root.
            pattern: Glob pattern, e.g. "*.py" or "**/*.py" (recursive).

        Returns:
            One absolute path per line (directories end with "/"),
            at most 200 entries.
        """
        base = self._get_absolute_path(directory)
        if not base.is_dir():
            return f"ListFilesError: not a directory: {directory}"
        try:
            paths = sorted(base.glob(pattern))
        except (OSError, ValueError, NotImplementedError) as e:
            return f"ListFilesError: {e}"

        entries = [str(p) + ("/" if p.is_dir() else "") for p in paths]
        if not entries:
            return "No matches found"
        if len(entries) > N_MAX_LINE:
            entries = entries[:N_MAX_LINE]
            entries.append(
                f"... truncated at {N_MAX_LINE} entries, "
                "refine your pattern"
            )
        return "\n".join(entries)

    def list_files(self, directory: str = ".", pattern: str = "*") -> str:
        """List files and directories matching a glob pattern.

        Args:
            directory: Absolute path, or path relative to the repo root.
            pattern: Glob pattern, e.g. "*.py" or "**/*.py" (recursive).

        Returns:
            One absolute path per line (directories end with "/"),
            at most 200 entries.
        """
        try:
            proc = subprocess.run(
                f"ls {directory} {pattern}",
                capture_output=True,
                check=True,
                shell=True,
                text=True,
            )
            output = proc.stdout.strip()
            if len(output) > MAX_OUTPUT_CHARS:
                return output[:MAX_OUTPUT_CHARS]
            return output
        except subprocess.CalledProcessError as e:
            return e.stderr.strip()
        except Exception as e:
            return str(e)

# =============================================

    def read_file(self, filepath: str, start_line: int, end_line: int) -> str:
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
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            content = content.replace(old_str, new_str, 1)

            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)
            return "SUCCESS"
        except Exception as e:
            return str(e)

    def search_code(self, pattern: str, file_pattern: str = "*") -> str:
        """Search the repository with a regular expression (ripgrep).

        Args:
            pattern: Regular expression to search for.
            file_pattern: Glob restricting the searched files, e.g. "*.py".

        Returns:
            Matches formatted as
            "<absolute_path>:<line_number> <line_content>",
            at most 200 matches.
        """
        return self._rg(f"--regexp={pattern}", f"--glob={file_pattern}")

    def search_function_or_class_definition_in_code(self, name: str) -> str:
        """Find where a Python function or class is defined.

        Args:
            name: Exact name of the function or class (Python identifier).

        Returns:
            Matches formatted as
            "<absolute_path>:<line_number> <line_content>".
        """
        if not name.isidentifier():
            return "SearchError: name must be a valid Python identifier"
        regex = rf"^\s*(async\s+def|def|class)\s+{name}\b"
        return self.search_code(regex, "*.py")

    def find_references(self, name: str, filepath: str, line: int) -> str:
        """Find textual usages of a Python identifier (not semantic).

        Args:
            name: Function or class name to look for (whole word).
            filepath: File containing the definition (excluded).
            line: Line of the definition in that file (1-indexed).

        Returns:
            Matches formatted as
            "<absolute_path>:<line_number> <line_content>".
        """
        if not name.isidentifier():
            return "SearchError: name must be a valid Python identifier"
        if line < 1:
            return "SearchError: line must be a positive integer"
        return self._rg(
            "--fixed-strings",
            "--word-regexp",
            "--glob=*.py",
            f"--regexp={name}",
            exclude_prefix=f"{self._get_absolute_path(filepath)}:{line}:",
        )

    def run_tests(self) -> str:
        """Execute the evaluation script.

        Returns:
            Exit code, stdout and stderr (only end of long outputs is kept).
        """
        try:
            proc = self._run(["bash", EVAL_SCRIPT], timeout=TEST_TIMEOUT)
        except subprocess.TimeoutExpired:
            return f"RunTestsError: timeout after {TEST_TIMEOUT}s"
        except OSError as e:
            return f"RunTestsError: {e}"
        return (
            f"Exit code: {proc.returncode}\n\n"
            f"STDOUT:\n{self._tail(proc.stdout)}\n\n"
            f"STDERR:\n{self._tail(proc.stderr)}"
        )

    def get_patch(self) -> str:
        """Retrieve the unified git diff of all changes in the repository.

        Returns:
            The diff, or "No changes" if the repository is unmodified.
        """
        try:
            proc = self._run(GIT_DIFF_CMD)
        except subprocess.TimeoutExpired:
            return "GetPatchError: timeout"
        except OSError as e:
            return f"GetPatchError: {e}"

        if proc.returncode != 0:
            err = proc.stderr.strip() or "no error message"
            return f"GetPatchError (code {proc.returncode}): {err}"
        return proc.stdout or "No changes"

    def run_command(self, command: str, workdir: str = ".") -> str:
        """Execute a shell command in a working directory.

        Args:
            command: Shell command line (run with bash -c).
            workdir: Absolute path, or path relative to the repo root.

        Returns:
            A JSON string: {"stdout": ..., "stderr": ..., "returncode": ...}.
        """
        try:
            proc = self._run(
                ["bash", "-c", command],
                cwd=str(self._get_absolute_path(workdir)),
                timeout=COMMAND_TIMEOUT,
            )
            result = {
                "stdout": self._tail(proc.stdout),
                "stderr": self._tail(proc.stderr),
                "returncode": proc.returncode,
            }
        except subprocess.TimeoutExpired:
            msg = f"RunCommandError: timeout after {COMMAND_TIMEOUT}s"
            result = {"stdout": "", "stderr": msg, "returncode": 124}
        except OSError as e:
            msg = f"RunCommandError: {e}"
            result = {"stdout": "", "stderr": msg, "returncode": 1}
        return json.dumps(result)


def parse() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run MCP server.")
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="HTTP port (omit for stdio)",
    )

    args = parser.parse_args()
    if args.port is not None and not 0 < args.port < 65536:
        parser.error("--port must be between 1 and 65535")

    return args


def main() -> None:
    args = parse()

    try:
        MCPServer().run(args.port)
    except KeyboardInterrupt:
        print("[INFO]: KeyboardInterrupt", file=sys.stderr)
    except Exception as e:
        print(f"[ERROR]: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()