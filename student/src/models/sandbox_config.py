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


class BuiltinsConfig(BaseModel):
    whitelist: set[str] = Field(default_factory=lambda: {
        "True", "False", "None", "int", "float", "str", "bool",
        "list", "dict", "set", "tuple", "bytes", "bytearray", "complex",
        "object", "__import__", "abs", "all", "any", "bin", "chr", "divmod",
        "enumerate", "filter", "format", "hasattr", "hash", "hex", "id",
        "isinstance", "issubclass", "iter", "len", "map", "max", "min",
        "next", "oct", "ord", "pow", "print", "range", "repr", "reversed",
        "round", "slice", "sorted", "sum", "super", "type", "zip",
        "Exception", "ArithmeticError", "AssertionError", "AttributeError",
        "EOFError", "ImportError", "IndexError", "KeyError", "MemoryError",
        "NameError", "NotImplementedError", "OSError", "OverflowError",
        "PermissionError", "RuntimeError", "StopIteration", "SyntaxError",
        "TypeError", "ValueError", "ZeroDivisionError",
    })


class ForbiddenAtributes(BaseModel):
    forbiddenattributes: list[str] = Field(
        default_factory=lambda: [
            "__bases__",
            "__subclasses__",
            "__code__",
            "func_code",
            "__globals__",
            "__closure__",
            "__builtins__",
            "__class__",
        ]
    )


class EnvironmentConfig(BaseModel):
    sandbox: SandboxConfig = Field(default_factory=SandboxConfig)
    white_list: BuiltinsConfig = Field(default_factory=BuiltinsConfig)
    forbidden_attributes: ForbiddenAtributes = Field(
        default_factory=ForbiddenAtributes)
