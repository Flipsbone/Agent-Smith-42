import io
import ast
import signal
# import asyncio
import fnmatch
import builtins
import traceback
from typing import Any
import readline  # noqa
from types import ModuleType
# from fastmcp.client.client import CallToolResult
from contextlib import redirect_stdout, redirect_stderr

# from sandbox.mcp_client import McpClient
# from sandbox.transformator import Transformator
from sandbox.errors.exceptions import SandboxTimeoutError
from sandbox.models.sandbox_config import EnvironmentConfig
from sandbox.memory_and_timeout import memory_limit, _on_timeout
from sandbox.models.execution_types import ExitStatus, ExecutionResult
# , TransportType


class Sandbox:

    def __init__(self, config: EnvironmentConfig) -> None:
        self.env_config = config
        self.finished: bool = False
        self.tools_docs: dict[str, str] = {}
        self.raw_tools: list[dict[str, Any]] = []
        self.restrict_env: dict[str, object] = self._create_restricted_env()

    # async def setup(self,  transport_type: TransportType) -> None:
    #     self.mcp_client = McpClient(transport_type)
    #     cleaner = Transformator(await self.mcp_client.get_tools())
    #     self.clean_tools = cleaner.get_clean_tools()
    #     self.raw_tools = cleaner.tools
    #     self.restrict_env = self._create_restricted_env()

    # def _register_tools(self, env: dict, tools: list) -> None:
    #     for each_tool in tools:
    #         self._add_tool(env, each_tool)

    # def _add_tool(self, env: dict, tool: dict) -> None:
    #     def sync_function(*args: Any, **kwargs: Any) -> CallToolResult:
    #         param = (list(tool["input_schema"]["properties"].keys()))
    #         zipped = list(zip(param, args))
    #         assigned = dict(zipped)
    #         assigned.update(kwargs)
    #         loop = asyncio.get_event_loop()
    #         return loop.run_until_complete(
    #             self.mcp_client.call_tool(
    #                 tool["name"], assigned
    #             )
    #         )
    #     env[tool["name"]] = sync_function

    # def retrieve_tools(self, mcp_client: MCPStdioClient) -> None:
    #     for name, func, description in mcp_client.list_tools():
    #         self.register_mcp_tool(name, func, description)

    # def get_tools_documentation(self) -> str:
    #     return "\n".join(
    #         f"- `{name}`: {desc}" for name, desc in self.tools_docs.items()
    #     )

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

        env: dict[str, object] = {
            "__builtins__": orig_builtins,
            "final_answer": self._final_answer,
        }
        for dunder in policy.allowed_dunders:
            env[dunder] = dunder

        # self._register_tools(env, self.raw_tools)

        return env

    def _secure_importer(
        self,
        module_name: str,
        globals: dict[str, object] | None = None,
        locals: dict[str, object] | None = None,
        fromlist: list[str] = [],
        level: int = 0
    ) -> ModuleType:
        is_allowed = any(
            fnmatch.fnmatch(module_name, pattern)
            for pattern in self.env_config.sandbox_config.authorized_imports
        )
        if not is_allowed:
            raise ImportError(f"Blocked import of {module_name}")
        return __import__(module_name, globals, locals, fromlist, level)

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
        self.finished = True
        self.final_code = final_code

    def interactive(self) -> None:
        while True:
            try:
                user_input = input("sandbox>>> ")
                if user_input == "exit":
                    raise SystemExit

                result = self.execute(user_input)

                if result.stdout:
                    print(result.stdout, end="")
                if result.stderr:
                    print(result.stderr, end="")

            except KeyboardInterrupt:
                print("\nCTRl + D to exit")
                continue
            except (EOFError, SystemExit):
                print("\nExiting sandbox.")
                break

    def execute(self, code: str) -> ExecutionResult:
        self.finished = False
        status = ExitStatus.VALID

        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()

        timeout = self.env_config.sandbox_config.max_execution_time_seconds
        max_memory_mb = self.env_config.sandbox_config.max_memory_mb

        previous_handler = signal.signal(signal.SIGALRM, _on_timeout)

        with (redirect_stdout(stdout_buf), redirect_stderr(stderr_buf)):

            try:
                self._verify_code_security(code)
                signal.setitimer(signal.ITIMER_REAL, timeout)

                try:
                    with memory_limit(max_memory_mb):
                        exec(code, self.restrict_env)

                finally:
                    signal.setitimer(signal.ITIMER_REAL, 0)

            except MemoryError:
                status = ExitStatus.MEMORY
                stderr_buf.write(
                    f"MemoryError: memory exceeded ({max_memory_mb} MB)\n")
            except SandboxTimeoutError:
                status = ExitStatus.TIMEOUT
                stderr_buf.write(
                    f"TimeoutError: time exceeded ({timeout}s)\n")
            except Exception:
                status = ExitStatus.CRASH
                stderr_buf.write(traceback.format_exc(limit=-3))

            finally:
                signal.signal(signal.SIGALRM, previous_handler)

        if self.finished:
            status = ExitStatus.FINISHED

        stdout = stdout_buf.getvalue()
        stderr = stderr_buf.getvalue()

        return ExecutionResult(stdout, stderr, status)
