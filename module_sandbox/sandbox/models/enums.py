from dataclasses import dataclass
from enum import Enum


class TransportType(Enum):
    STDIO = "stdio"
    HTTP = "http"


class ExitStatus(Enum):
    VALID = "No error occurs."
    CRASH = "Error occurs."
    MEMORY = "memory limit exceeded"
    TIMEOUT = "timeout error occurs."
    FINISHED = "Finished the whole exercise."


@dataclass
class ExecutionResult:
    stdout: str
    stderr: str
    status: ExitStatus


@dataclass
class AssertOutput:  # make sure if it still important to have that dataclass because llm make our assert # noqa: E501
    code_check: str
    status: ExitStatus
    stderr: str
