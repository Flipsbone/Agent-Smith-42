import sys

from .white_list import builtins_whitelist


class Sandbox:
    # to see how to implement sandbox config

    def __init__(self, sandbox_config: None = None):
        main = sys.modules["__main__"].__dict__
        orig_builtins = dict(main["__builtins__"].__dict__)

        for builtin in list(orig_builtins.keys()):
            if builtin not in builtins_whitelist:
                del orig_builtins[builtin]
        self.restrict_env = {
                    "__builtins__": orig_builtins
                    }

    def execute_code(self, code_str: str):
        exec(code_str, self.restrict_env)
