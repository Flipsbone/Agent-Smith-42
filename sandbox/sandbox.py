import contextlib
import io
import builtins
import traceback
import ast
from types import ModuleType, MappingProxyType
from src.enums import AssertOutput, ExitStatus
from src.models import SandboxConfig
from src.models import ExecutionResult


class Sandbox:

    def __init__(self, config: SandboxConfig) -> None:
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
        safe_builtins = MappingProxyType(orig_builtins)

        env: dict = {
            "__builtins__": safe_builtins,
            "final_answer": self._final_answer,
        }

        for dunder in self.allowed_dunders:
            env[dunder] = dunder

        return env

    def _secure_importer(
        self,
        module_name: str,
        globals: dict = {},
        locals: dict = {},
        fromlist: list = [],
        level: int = 0
    ) -> ModuleType:
        if module_name in self.safe_modules:
            return __import__(
                module_name,
                globals,
                locals,
                fromlist,
                level
            )
        else:
            raise ImportError(f"Blocked import of {module_name}")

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
