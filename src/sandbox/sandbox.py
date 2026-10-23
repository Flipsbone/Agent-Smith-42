import contextlib
import io
import logging
import sys
import traceback
from dataclasses import dataclass

from src.models import SandboxConfig

from .white_list import builtins_whitelist

logger = logging.getLogger(__name__)

@dataclass
class SandboxOutput:
    stdout: str
    stderr: str

class Sandbox:
    # to see how to implement sandbox config
    # Could do a context manager

    def __init__(self, sandbox_config: None | SandboxConfig) -> None:
        if sandbox_config is None:
            self.sandbox_config: SandboxConfig = SandboxConfig()
        self.finished: bool = False
        self.safe_modules: list[str] = SandboxConfig().authorized_imports

        main = sys.modules["__main__"].__dict__
        orig_builtins = dict(main["__builtins__"].__dict__)
        orig_builtins["__import__"] = self._safe_import(__import__, self.safe_modules)

        for builtin in list(orig_builtins.keys()):
            if builtin not in builtins_whitelist:
                del orig_builtins[builtin]
        self.restrict_env = {
                    "__builtins__": orig_builtins
                    }

    def _safe_import(self, __import__, module_whitelist):
        def safe_import(module_name, globals={}, locals={}, fromlist=[], level=-1):
            if module_name in module_whitelist:
                  return self.my_importer(module_name, globals, locals, fromlist, level)
            else:
                raise ImportError(f"Blocked import of {module_name}")
        return safe_import

    def my_importer(self, module_name, globals={} , locals={}, fromlist=[], level=-1):
        return __import__(
            module_name,
            globals,
            locals,
            fromlist,
            level
        )

    def execute_code(self, code_str: str) -> SandboxOutput | str:
        try:
            stdout_buf = io.StringIO()
            stderr_buf = io.StringIO()

            with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
                exec(code_str, self.restrict_env)
                data = SandboxOutput(stdout_buf.getvalue(), stderr_buf.getvalue())
            return data
        except Exception:
            return (traceback.format_exc())
