import io
import ast
import time
import fnmatch
import builtins
import traceback
import contextlib
from types import ModuleType
<<<<<<< Updated upstream
from typing import Callable
from mcp_serveur import MCPStdioClient  # adapt when server will be creat
from sandbox.models.execution_types import AssertOutput, ExitStatus
from sandbox.models.sandbox_config import EnvironmentConfig
=======
from multiprocessing import Process

>>>>>>> Stashed changes
from sandbox.models.sandbox_model import ExecutionResult
from sandbox.models.sandbox_config import EnvironmentConfig
from sandbox.models.execution_types import AssertOutput, ExitStatus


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

    def retrieve_tools(self, mcp_client: MCPStdioClient) -> None:
        for name, func, description in mcp_client.list_tools():
            self.register_mcp_tool(name, func, description)

    def register_mcp_tool(
            self, name: str, func: Callable, description: str) -> None:
        self.restrict_env[name] = func
        self.tools_docs[name] = description

    def get_tools_documentation(self) -> str:
        return "\n".join(
            f"- `{name}`: {desc}" for name, desc in self.tools_docs.items()
        )

    def interactive(self) -> None:
        while True:
            try:
                user_input = input("sandbox>>> ")
                if user_input == 'exit':
                    continue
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

    def execute_worker(self, code: str) -> tuple[str, str]:
        t = 0
        timeout = self.sandbox_config.sandbox.max_execution_time_seconds

        process = Process(target=exec, args=(code, self.restrict_env))
        process.start()
        while process.is_alive():
            time.sleep(100)
            t += 100
            if t > timeout:
                process.close()

        return ()

    def execute(
        self,
        code: str
    ) -> ExecutionResult:
        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()
        output_status = ExitStatus.VALID

        with (
            contextlib.redirect_stdout(stdout_buf),
            contextlib.redirect_stderr(stderr_buf)
        ):
            try:
                self._verify_code_security(code)
                # import subprocess
                # subprocess.run(
                #     'exec(code_str, self.restrict_env)',
                #     timeout=timeout
                # )
                # exec(code_str, self.restrict_env)  # noqa: S102
                self.execute_worker(code)
            except Exception:  # noqa: BLE001
                output_status = ExitStatus.CRASH
                stderr_buf.write(traceback.format_exc())

        if self.finished:
            output_status = ExitStatus.FINISHED

        output_stdout = stdout_buf.getvalue()
        output_stderr = stderr_buf.getvalue()

        return ExecutionResult(output_stdout, output_stderr, output_status)

    def run_asserts(self, checks: list[str]) -> list[AssertOutput]:

        output = []
        stderr_buf = io.StringIO()

        build = None
        with (contextlib.redirect_stderr(stderr_buf)):
            for each_check in checks:
                try:
                    self._verify_code_security(each_check)
                    exec(each_check, self.restrict_env)  # noqa: S102
                    build = AssertOutput(
                        each_check,
                        ExitStatus.VALID,
                        ""
                    )
                except BaseException:  # noqa: BLE001
                    build = AssertOutput(
                        each_check,
                        ExitStatus.CRASH,
                        traceback.format_exc()
                    )
                finally:
                    if build is not None:
                        output.append(build)
        return output
