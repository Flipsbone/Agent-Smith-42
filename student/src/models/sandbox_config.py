from typing import List
from pydantic import BaseModel, Field, field_validator
from pydantic_core import PydanticCustomError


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


class SecureSandboxConfig(SandboxConfig):

    @field_validator("authorized_imports")
    @classmethod
    def check_imports(cls, value: list[str]) -> list[str]:
        if value != SandboxConfig().authorized_imports:
            raise PydanticCustomError(
                "authorized_imports_error",
                "authorized_imports has been modify")
        return value

    @field_validator("allowed_directories")
    @classmethod
    def check_directories(cls, value: list[str]) -> list[str]:
        if value != SandboxConfig().allowed_directories:
            raise PydanticCustomError(
                "allowed_directories",
                "allowed_directories has been modify")
        return value

    @field_validator("max_execution_time_seconds")
    @classmethod
    def check_time(cls, value: int) -> int:
        if not value == 30:
            raise PydanticCustomError(
                "max_execution_time_seconds",
                "Time must be 30.")
        return value

    @field_validator("max_memory_mb")
    @classmethod
    def check_memory(cls, value: int) -> int:
        if not value == 512:
            raise PydanticCustomError(
                "max_memory_mb",
                "Memory must be 512MB.")
        return value
