import contextlib
import io
import logging
import sys
import traceback
from collections.abc import Callable
from enum import Enum
from types import ModuleType

from src.models import SandboxConfig

from .white_list import builtins_whitelist

logger = logging.getLogger(__name__)


class OutputStatus(Enum):
    VALID = "No error occurs."
    ERR = "One assert or more failed."
    CRASH = "Error occurs."
    STOP = "Ctrl + C or Ctrl + d"
    # to see what to do witch ctrl + c and d adapt behavior
    FINISHED = "Finished the whole exercise"


class Sandbox:

    def __init__(self, config: None | SandboxConfig = None) -> None:
        self.sandbox_config = config if config is not None else SandboxConfig()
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

        orig_builtins["__import__"] = self._safe_import(
            __import__,
            self.safe_modules
            )
        for builtin in list(orig_builtins.keys()):
            if builtin not in builtins_whitelist:
                del orig_builtins[builtin]
        return {
            "__builtins__": orig_builtins,
            "final_answer": self._final_answer
            }

    def _safe_import(
            self,
            __import__: Callable[..., ModuleType],
            module_whitelist: list[str]
            ) -> Callable[..., ModuleType]:
        def safe_import(
                module_name: str,
                globals: dict = {},
                locals: dict = {},
                fromlist: list = [],
                level: int = (-1)
                ) -> ModuleType:
            if module_name in module_whitelist:
                return self.my_importer(
                    module_name,
                    globals,
                    locals,
                    fromlist,
                    level
                    )
            else:
                raise ImportError(f"Blocked import of {module_name}")
        return safe_import

    def my_importer(
            self,
            module_name: str,
            globals: dict = {},
            locals: dict = {},
            fromlist: list = [],
            level: int = (-1)
            ) -> ModuleType:
        return __import__(
            module_name,
            globals,
            locals,
            fromlist,
            level
        )

    def _final_answer(self, answer: str) -> None:
        self.final_value = str(answer)
        self.finished = True

    def execute(
        self,
        code_str: str
    ) -> tuple[str, str, OutputStatus]:
        stdout_buf = io.StringIO()
        stderr_buf = io.StringIO()
        output_status = OutputStatus.VALID
        if self.finished:
            output_status = OutputStatus.FINISHED

        with (
            contextlib.redirect_stdout(stdout_buf),
            contextlib.redirect_stderr(stderr_buf)
        ):
            try:
                exec(code_str, self.restrict_env)  # noqa: S102
            except Exception:  # noqa: BLE001
                output_status = OutputStatus.CRASH
                stderr_buf.write(traceback.format_exc())

        # if ctrl c or ctrl d return directly STOP to see

        # to take the assert and test them
        # if the assert test error returh ERR
        # no calling them together but separate later clearer and cleaner

        output_stdout = stdout_buf.getvalue()
        output_stderr = stderr_buf.getvalue()

        return output_stdout, output_stderr, output_status

    def run_asserts(self, checks: list[str]) -> list:

        err = []
        stderr_buf = io.StringIO()

        with (contextlib.redirect_stderr(stderr_buf)):
            for each_check in checks:
                try:
                    exec(each_check)  # noqa: S102
                except BaseException:  # noqa: BLE001
                    err.append(
                        (each_check, stderr_buf.write(traceback.format_exc()))
                    )
        return err

