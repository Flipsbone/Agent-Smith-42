import contextlib
import logging
import sys
import traceback

logger = logging.getLogger(__name__)
from src.models import SandboxConfig

from .white_list import builtins_whitelist


class Sandbox:
    # to see how to implement sandbox config

    def __init__(self, sandbox_config: None | SandboxConfig) -> None:
        if sandbox_config is None:
            self.sandbox_config = SandboxConfig()
        self.finished = False
        self.safe_modules = SandboxConfig().authorized_imports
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

    def execute_code(self, code_str: str):
        try:
            exec(code_str, self.restrict_env)
            stdout = contextlib.redirect_stdout()
            stderr = contextlib.redirect_stderr()
        except Exception:
            return (traceback.format_exc())
