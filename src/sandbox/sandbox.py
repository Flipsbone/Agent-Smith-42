import contextlib
import io
import logging
import sys
import traceback
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from types import ModuleType

from src.models import SandboxConfig
from src.sandbox.white_list import builtins_whitelist

logger = logging.getLogger(__name__)


class ExitStatus(Enum):
    VALID = "No error occurs."
    CRASH = "Error occurs"
    FINISHED = "Finished the whole exercise"


@dataclass
class AssertOutput:
    code_check: str
    status: ExitStatus
    stderr: str


class Sandbox:

    def __init__(self, config: SandboxConfig) -> None:
        self.sandbox_config = config
        self.finished: bool = False
        self.safe_modules: list[str] = self.sandbox_config.authorized_imports
        self.restrict_env: dict = self._create_restricted_env()

    def interactive(self) -> None:
        while True:
            try:
                user_input = input("sandbox>>> ")
                output_stdout, output_stderr, _ = self.execute(user_input)

                if output_stdout:
                    print(output_stdout, end="")
                if output_stderr:
                    print(output_stderr, end="")

            except KeyboardInterrupt:
                print("\nCTRl + D to exit")
                continue
            except EOFError:
                print("\nExiting sandbox.")
                break

    def _create_restricted_env(self) -> dict:
        main = sys.modules["__main__"].__dict__

        orig_builtins: dict[str, Callable[..., ModuleType]] = dict(
            main["__builtins__"].__dict__
            )

        orig_builtins["__import__"] = self._secure_importer
        for builtin in list(orig_builtins.keys()):
            if builtin not in builtins_whitelist:
                del orig_builtins[builtin]
        return {
            "__builtins__": orig_builtins,
            "final_answer": self._final_answer
            }

    def _secure_importer(
        self,
        module_name: str,
        globals: dict = {},
        locals: dict = {},
        fromlist: list = [],
        level: int = (-1)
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
    ) -> tuple[str, str, ExitStatus]:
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

        return output_stdout, output_stderr, output_status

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
