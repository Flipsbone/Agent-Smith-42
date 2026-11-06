import builtins
import contextlib
import io
import logging
import traceback
from types import MappingProxyType, ModuleType

from sandbox.enums import AssertOutput, ExitStatus
from sandbox.sandbox_config import EnvironmentConfig
from sandbox.sandbox_model import ExecutionResult

logger = logging.getLogger(__name__)


class Sandbox:

    def __init__(self, config: EnvironmentConfig) -> None:
        self.sandbox_config = config
        self.finished: bool = False
        self.safe_modules: list[str] = (
            self.sandbox_config.sandbox.authorized_imports)
        self.white_list: list[str] = (
           self.sandbox_config.white_list.whitelist)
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
        orig_builtins["__import__"] = self._secure_importer
        for builtin in list(orig_builtins.keys()):
            if builtin not in self.white_list:
                del orig_builtins[builtin]
        safe_builtins = MappingProxyType(orig_builtins)
        return {
            "__builtins__": safe_builtins,
            "final_answer": self._final_answer
            }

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
