from typing import List
from pydantic import BaseModel, Field


class SandboxConfig(BaseModel):
    """Sandbox configuration for student solutions.

    Uses allowlist approach: only imports in authorized_imports are allowed.
    Everything else is blocked by default.
    """
    authorized_imports: List[str] = Field(default_factory=lambda: [
        "math", "math.*",
        "collections", "collections.*",
        "itertools", "re", "json",
        "typing", "typing.*",
        "functools", "operator",
        "heapq", "bisect", "copy",
        "string", "random",
        "datetime", "datetime.*",
        "array", "cmath",
    ])
    allowed_directories: List[str] = Field(default_factory=lambda: [
        "/testbed", "/tmp/agent"
    ])
    max_execution_time_seconds: int = 30
    max_memory_mb: int = 512


class BuiltinsPolicy(BaseModel):
    whitelist: list[str] = Field(default_factory=lambda: [
        "True", "False", "None", "int", "float", "str", "bool",
        "list", "dict", "set", "tuple", "bytes", "bytearray", "complex",
        "object", "__import__", "__build_class__", "abs", "all", "any", "bin",
        "chr", "divmod", "enumerate", "filter", "format", "hasattr", "hash",
        "hex", "id", "isinstance", "issubclass", "iter", "len", "map", "max",
        "min", "next", "oct", "ord", "pow", "print", "range", "repr",
        "reversed", "round", "slice", "sorted", "sum", "super", "type", "zip",
        "Exception", "ArithmeticError", "AssertionError", "AttributeError",
        "EOFError", "ImportError", "IndexError", "KeyError", "MemoryError",
        "NameError", "NotImplementedError", "OSError", "OverflowError",
        "PermissionError", "RuntimeError", "StopIteration", "SyntaxError",
        "TypeError", "ValueError", "ZeroDivisionError",
    ])


class AstSecurityPolicy(BaseModel):
    dynamic_code_names: list[str] = Field(
        default_factory=lambda: [
            "compile",
            "eval",
            "exec",
            "CodeType",
            "FunctionType",
            "LambdaType",
            "ModuleType",
        ]
    )
    forbidden_attributes: list[str] = Field(
        default_factory=lambda: [
            "gi_frame", "gi_code", "gi_yieldfrom",
            "cr_frame", "cr_code", "cr_await",
            "ag_frame", "ag_code",
            "f_back", "f_builtins", "f_code",
            "f_globals", "f_locals", "f_trace",
            "tb_frame", "tb_next",
            "func_code", "func_globals", "func_closure",
        ]
    )
    allowed_dunders: list[str] = Field(
        default_factory=lambda: [
            "__init__",
            "__name__",
            "__doc__",
        ]
    )


class EnvironmentConfig(BaseModel):
    sandbox: SandboxConfig = Field(default_factory=SandboxConfig)
    builtins_policy: BuiltinsPolicy = Field(default_factory=BuiltinsPolicy)
    ast_policy: AstSecurityPolicy = Field(default_factory=AstSecurityPolicy)
