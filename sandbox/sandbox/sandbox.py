import ast
import asyncio
import builtins
import fnmatch
import io
import readline  # noqa
import signal
import traceback
from codeop import compile_command as compile_cmd
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import ModuleType
from typing import IO, Any

from mcp.types import Tool

from sandbox.errors.exceptions import SandboxTimeoutError
from sandbox.mcp_client import McpClient
from sandbox.memory_and_timeout import _on_timeout, memory_limit
from sandbox.models.execution_types import (
    ExecutionResult,
    TransportData,
)
from sandbox.models.sandbox_config import EnvironmentConfig
from sandbox.transformator import DataMCP, Transformator


class Sandbox:
    def __init__(self, config: EnvironmentConfig) -> None:
        self.env_config = config
        self.finished: bool = False
        self.tools_docs: dict[str, str] = {}
        self.raw_tools: list[Tool] = []
        self.transport: TransportData | None = None
        self.solution: str = ""

    async def setup(
        self,
        transport: TransportData | None,
    ) -> None:
        self.transport = transport
        if transport:
            self.mcp_client = McpClient(transport)

            raw_data = DataMCP(
                self.mcp_client.client,
                await self.mcp_client.list_prompts(),
                await self.mcp_client.list_resources(),
                await self.mcp_client.list_tools()
            )

            transformator = Transformator(raw_data)

            self.tools = transformator.get_clean_tools()
            self.prompts = transformator.get_clean_prompts()
            self.callable_prompts = transformator.get_callable_prompts()
            self.callable_tools = transformator.get_callable_tools()
            self.ressources = await transformator.get_clean_ressources()

        self.restrict_env: dict[str, object] = self._create_restricted_env()
        self.secure_env: dict[str, object] = self.restrict_env.copy()

    def _create_restricted_env(self) -> dict[str, object]:
        policy = self.env_config.ast_policy
        orig_builtins = dict(builtins.__dict__)

        for builtin in list(orig_builtins.keys()):
            if (
                builtin not in self.env_config.builtins_policy.whitelist
                or builtin in policy.dynamic_code_names
            ):
                del orig_builtins[builtin]
        orig_builtins["__import__"] = self._secure_importer
        orig_builtins["open"] = self._secure_open

        env: dict[str, object] = {
            "__builtins__": orig_builtins,
            "final_answer": self._final_answer,
        }
        for dunder in policy.allowed_dunders:
            env[dunder] = dunder
        if self.transport:
            self._register_tools(env)
            self._register_prompts(env)
            self.register_ressource(env)
        return env

    def register_ressource(self, env: dict[str, object]) -> None:
        def sync_ressource(uri: str) -> Any:
            result = self._run_async(self.mcp_client.call_ressource(uri))
            return result[0].text
        env["get_ressource"] = sync_ressource
# to tell the LLM it can calls the get ressource function with the correct URI

    def _register_tools(
        self, env: dict[str, object]
    ) -> None:
        for each_tool in self.callable_tools:
            self._add_tool(env, each_tool)

    def _add_tool(self, env: dict[str, object], tool: dict[str, Any]) -> None:
        def sync_function(*args: Any, **kwargs: Any) -> Any:
            param = list(tool["input_schema"]["properties"].keys())
            zipped = list(zip(param, args))
            assigned = dict(zipped)
            assigned.update(kwargs)
            result = self._run_async(
                self.mcp_client.call_tool(tool["name"], assigned)
            )
            return result.data
        env[tool["name"]] = sync_function

    def _run_async(self, coro: Any) -> Any:
        loop = asyncio.get_event_loop()
        remaining, interval = signal.setitimer(signal.ITIMER_REAL, 0)
        output = loop.run_until_complete(coro)
        signal.setitimer(signal.ITIMER_REAL, remaining, interval)
        return output

    def _register_prompts(self, env: dict[str, object]) -> None:
        for prompt in self.callable_prompts:
            self._add_prompt(env, prompt)

    def _add_prompt(self, env: dict[str, object], prompt: dict) -> None:
        def sync_prompt(*args: Any, **kwargs: Any) -> Any:
            param = [x["name"] for x in prompt["arguments"]]
            zipped = list(zip(param, args))
            assigned = dict(zipped)
            assigned.update(kwargs)
            result = self._run_async(
                self.mcp_client.call_prompt(prompt["name"], assigned)
            )
            messages = [mess.content.text for mess in result.messages]
            return "\n".join(messages)
        env[prompt["name"]] = sync_prompt

    def _secure_importer(
        self,
        module_name: str,
        globals: dict[str, object] = {},
        locals: dict[str, object] = {},
        fromlist: list[str] = [],
        level: int = 0,
    ) -> ModuleType:
        is_allowed = any(
            fnmatch.fnmatch(module_name, pattern)
            for pattern in self.env_config.sandbox_config.authorized_imports
        )
        if not is_allowed:
            raise ImportError(f"Blocked import of {module_name}")
        return __import__(module_name, globals, locals, fromlist, level)

    def _is_path_allowed(self, target: Path) -> bool:
        allowed_dirs = self.env_config.sandbox_config.allowed_directories

        for directory in allowed_dirs:
            allowed_path = Path(directory).resolve()
            if target.is_relative_to(allowed_path):
                return True
        return False

    def _secure_open(
            self, file: str, mode: str = "r",
            encoding: str | None = None) -> IO[Any]:

        target = Path(file).resolve()
        if not self._is_path_allowed(target):
            raise PermissionError(f"Blocked file access: {target}")
        return builtins.open(target, mode=mode, encoding=encoding)

    def _verify_code_security(self, code_str: str) -> None:
        policy = self.env_config.ast_policy

        tree = ast.parse(code_str)

        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                name = node.attr
                element_type = "attribute"
                is_forbidden = name in policy.forbidden_attributes
            elif isinstance(node, ast.Name):
                name = node.id
                element_type = "identifier"
                is_forbidden = name in policy.dynamic_code_names
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = node.name
                element_type = "function definition"
                is_forbidden = name in policy.forbidden_attributes
            else:
                continue

            if is_forbidden or (
                name.startswith("__") and name not in policy.allowed_dunders
            ):
                raise PermissionError(
                    f"Use of {element_type} '{name}' is forbidden "
                    "by sandbox policy"
                )

    def _final_answer(self, final_code: str) -> None:
        self.solution = final_code

    def _restore_protected_names(self) -> None:
        for name, original_value in self.secure_env.items():
            if self.restrict_env.get(name) is not original_value:
                self.restrict_env[name] = original_value

    def interactive(self) -> None:
        lines: list[str] = []

        while True:
            try:
                line = input("... " if lines else "sandbox>>> ")
                if not lines and line == "exit":
                    raise SystemExit
                lines.append(line)
                code_block = "\n".join(lines)
                try:
                    if compile_cmd(code_block) is None:
                        continue
                except (SyntaxError, OverflowError, ValueError):
                    pass
                lines.clear()
                if code_block.strip():
                    result = self.execute(code_block)
                    if result.stdout:
                        print(result.stdout, end="")
                    if result.stderr:
                        print(result.stderr, end="")
            except KeyboardInterrupt:
                lines.clear()
                print("\nCTRl + D to exit")
            except (EOFError, SystemExit):
                print("\nExiting sandbox.")
                break

    def execute(self, code: str) -> ExecutionResult:
        self.solution = ''

        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()

        timeout = self.env_config.sandbox_config.max_execution_time_seconds
        max_memory = self.env_config.sandbox_config.max_memory_mb

        previous_handler = signal.signal(signal.SIGALRM, _on_timeout)

        with redirect_stdout(stdout_buf), redirect_stderr(stderr_buf):
            try:
                self._restore_protected_names()
                self._verify_code_security(code)
                signal.setitimer(signal.ITIMER_REAL, timeout)

                try:
                    with memory_limit(max_memory):
                        exec(code, self.restrict_env)

                finally:
                    signal.setitimer(signal.ITIMER_REAL, 0)

            except MemoryError:
                stderr_buf.write(f"MemoryError: exceeded ({max_memory} MB)\n")
            except SandboxTimeoutError:
                stderr_buf.write(f"TimeoutError: time exceeded ({timeout}s)\n")
            except Exception:
                stderr_buf.write(traceback.format_exc(limit=-3))

            finally:
                signal.signal(signal.SIGALRM, previous_handler)

        stdout = stdout_buf.getvalue()
        stderr = stderr_buf.getvalue()

        return ExecutionResult(stdout, stderr, self.solution)
