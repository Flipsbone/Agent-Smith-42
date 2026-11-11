import io
import ast
import signal
import fnmatch
import builtins
import traceback
import contextlib
from typing import Any
from types import ModuleType
# from typing import Callable
# from mcp_serveur import MCPStdioClient  # adapt when server will be creat

from sandbox.memory_limit import memory_limit
from sandbox.models.execution_types import ExitStatus
from sandbox.models.sandbox_model import ExecutionResult
from sandbox.errors.exceptions import SandboxTimeoutError
from sandbox.models.sandbox_config import EnvironmentConfig


class Sandbox:

    def __init__(self, config: EnvironmentConfig) -> None:
        self.sandbox_config = config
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
        self.tools_docs: dict[str, str] = {}
        self.restrict_env: dict[str, object] = self._create_restricted_env()

    # def retrieve_tools(self, mcp_client: MCPStdioClient) -> None:
    #     for name, func, description in mcp_client.list_tools():
    #         self.register_mcp_tool(name, func, description)

    # def register_mcp_tool(
    #         self, name: str, func: Callable, description: str) -> None:
    #     self.restrict_env[name] = func
    #     self.tools_docs[name] = description

    # def get_tools_documentation(self) -> str:
    #     return "\n".join(
    #         f"- `{name}`: {desc}" for name, desc in self.tools_docs.items()
    #     )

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
            except EOFError:
                print("\nExiting sandbox.")
                break
            except SystemExit:
                print("Exiting sandbox.")
                break

    def _create_restricted_env(self) -> dict[str, object]:
        orig_builtins = dict(builtins.__dict__)
        for builtin in list(orig_builtins.keys()):
            if (
                builtin not in self.white_list
                or builtin in self.dynamic_code_names
            ):
                del orig_builtins[builtin]
        orig_builtins["__import__"] = self._secure_importer

        env: dict[str, object] = {
            "__builtins__": orig_builtins,
            "final_answer": self._final_answer,
        }
        for dunder in self.allowed_dunders:
            env[dunder] = dunder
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

    def execute(self, code: str) -> ExecutionResult:
        self.finished = False
        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()
        output_status = ExitStatus.VALID
        timeout = self.sandbox_config.sandbox.max_execution_time_seconds
        max_memory_mb = self.sandbox_config.sandbox.max_memory_mb

        def _on_timeout(_: int, __: Any) -> None:
            raise SandboxTimeoutError(f"sandbox time out: {timeout}s")

        previous_handler = signal.signal(signal.SIGALRM, _on_timeout)

        with (
            contextlib.redirect_stdout(stdout_buf),
            contextlib.redirect_stderr(stderr_buf)
        ):
            try:
                self._verify_code_security(code)
                signal.setitimer(signal.ITIMER_REAL, timeout)
                try:
                    with memory_limit(max_memory_mb):
                        exec(code, self.restrict_env)
                finally:
                    signal.setitimer(signal.ITIMER_REAL, 0)

            except MemoryError:
                output_status = ExitStatus.MEMORY
                stderr_buf.write(
                    f"MemoryError: memory exceeded ({max_memory_mb} MB)\n")

            except SandboxTimeoutError:
                output_status = ExitStatus.TIMEOUT
                stderr_buf.write(
                    f"TimeoutError: time exceeded ({timeout}s)\n")

            except Exception:
                output_status = ExitStatus.CRASH
                stderr_buf.write(traceback.format_exc(limit=-3))

            finally:
                signal.signal(signal.SIGALRM, previous_handler)

        if self.finished:
            output_status = ExitStatus.FINISHED

        output_stdout = stdout_buf.getvalue()
        output_stderr = stderr_buf.getvalue()

        return ExecutionResult(output_stdout, output_stderr, output_status)
