import io
import ast
import signal
import fnmatch
import builtins
import traceback
import readline  # noqa
from types import ModuleType
from contextlib import redirect_stdout, redirect_stderr
# from typing import Callable
# from mcp_serveur import MCPStdioClient  # adapt when server will be creat

from sandbox.models.execution_types import ExitStatus
from sandbox.errors.exceptions import SandboxTimeoutError
from sandbox.models.sandbox_config import EnvironmentConfig
from sandbox.memory_and_timeout import memory_limit, _on_timeout


class Sandbox:

    def __init__(self, config: EnvironmentConfig) -> None:
        self.env_config = config
        self.finished: bool = False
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

                stdout, stderr, _ = self.execute(user_input)

                if stdout:
                    print(stdout, end="")
                if stderr:
                    print(stderr, end="")

            except KeyboardInterrupt:
                print("\nCTRl + D to exit")
                continue
            except (EOFError, SystemExit):
                print("\nExiting sandbox.")
                break

    def execute(self, code: str) -> tuple[str, str, ExitStatus]:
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

        return stdout_buf.getvalue(), stderr_buf.getvalue(), status
