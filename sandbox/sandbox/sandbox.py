import ast
import asyncio
import builtins
import contextlib
import fnmatch
import io
import traceback
from types import ModuleType
from typing import Any

from fastmcp.client.client import CallToolResult

from sandbox.enums import ExitStatus, TransportData
from sandbox.mcp_client import McpClient
from sandbox.sandbox_config import EnvironmentConfig
from sandbox.sandbox_model import ExecutionResult
from sandbox.transformator import Transformator


class Sandbox:

    def __init__(self, config: EnvironmentConfig) -> None:
        self.sandbox_config = config
# to add all the function to the namespace/environnement of the sandbox

        self.finished: bool = False
        self.safe_modules: list[str] = (
            self.sandbox_config.sandbox.authorized_imports)
        self.white_list: list[str] = (
           self.sandbox_config.builtins_policy.whitelist)
        self.forbidden_attributes: list[str] = (
            self.sandbox_config.ast_policy.forbidden_attributes)
        self.dynamic_code_names: list[str] = (
            self.sandbox_config.ast_policy.dynamic_code_names)
        self.allowed_dunders: list[str] = (
            self.sandbox_config.ast_policy.allowed_dunders)
        self.raw_tools: list[dict[str, Any]] | None = None

    async def setup(
            self,
            transport: TransportData | None,
    ) -> None:
        if transport:
            self.mcp_client = McpClient(transport)
            cleaner = Transformator(await self.mcp_client.get_tools())
            self.clean_tools = cleaner.get_clean_tools()
            self.raw_tools = cleaner.tools
        else:
            self.raw_tools = None
        self.restrict_env: dict = self._create_restricted_env()

    def interactive(self) -> None:
        while True:
            try:
                user_input = input("sandbox>>> ")
                result = self.execute(user_input)

                if result.stdout:
                    print(result.stdout, end="")
                if result.stderr:
                    print(result.stderr, end="")

            except KeyboardInterrupt:
                print("\nCTRl + D to exit")
                continue
            except EOFError:
                print("\nExiting sandbox.")
                break

    def _create_restricted_env(self) -> dict:
        orig_builtins = dict(builtins.__dict__)
        for builtin in list(orig_builtins.keys()):
            if (
                builtin not in self.white_list
                or builtin in self.dynamic_code_names
            ):
                del orig_builtins[builtin]
        orig_builtins["__import__"] = self._secure_importer

        env: dict = {
            "__builtins__": orig_builtins,
            "final_answer": self._final_answer,
        }
        for dunder in self.allowed_dunders:
            env[dunder] = dunder
        if self.raw_tools:
            self._register_tools(env, self.raw_tools)
        return env

    def _register_tools(self, env: dict, tools: list) -> None:
        for each_tool in tools:
            self._add_tool(env, each_tool)

    def _add_tool(self, env: dict, tool: dict) -> None:
        def sync_function(*args: Any, **kwargs: Any) -> CallToolResult:
            param = (list(tool["input_schema"]["properties"].keys()))
            zipped = list(zip(param, args))
            assigned = dict(zipped)
            assigned.update(kwargs)
            loop = asyncio.get_event_loop()
            return loop.run_until_complete(
                self.mcp_client.call_tool(
                    tool["name"], assigned
                )
            )
        env[tool["name"]] = sync_function

    def _secure_importer(
        self,
        module_name: str,
        globals: dict = {},
        locals: dict = {},
        fromlist: list = [],
        level: int = 0
    ) -> ModuleType:
        is_allowed = any(
            fnmatch.fnmatch(module_name, pattern)
            for pattern in self.safe_modules
        )
        if not is_allowed:
            raise ImportError(f"Blocked import of {module_name}")
        return __import__(module_name, globals, locals, fromlist, level)

    def _final_answer(self, final_code: str) -> None:
        self.finished = True
        self.final_code = final_code

    def _verify_code_security(self, code_str: str) -> None:
        tree = ast.parse(code_str)
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                name = node.attr
                element_type = "attribute"
                is_forbidden = name in self.forbidden_attributes
            elif isinstance(node, ast.Name):
                name = node.id
                element_type = "identifier"
                is_forbidden = name in self.dynamic_code_names
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                name = node.name
                element_type = "function definition"
                is_forbidden = name in self.forbidden_attributes
            else:
                continue
            if is_forbidden or (
                name.startswith("__") and name not in self.allowed_dunders
            ):
                raise PermissionError(
                    f"Use of {element_type} '{name}' is forbidden "
                    "by sandbox policy"
                )

    def execute(
        self,
        code_str: str
    ) -> ExecutionResult:
        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()
        output_status = ExitStatus.VALID

        with (
            contextlib.redirect_stdout(stdout_buf),
            contextlib.redirect_stderr(stderr_buf)
        ):
            try:
                self._verify_code_security(code_str)
                exec(code_str, self.restrict_env)  # noqa: S102
            except Exception:  # noqa: BLE001
                output_status = ExitStatus.CRASH
                stderr_buf.write(traceback.format_exc())

        if self.finished:
            output_status = ExitStatus.FINISHED

        output_stdout = stdout_buf.getvalue()
        output_stderr = stderr_buf.getvalue()

        return ExecutionResult(output_stdout, output_stderr, output_status)
