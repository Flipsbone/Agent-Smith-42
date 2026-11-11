from dataclasses import dataclass
from enum import Enum


class ExitStatus(Enum):
    VALID = "No error occurs."
    CRASH = "Error occurs."
    TIMEOUT = "timeout error occurs."
    MEMORY = "max memory error occurs."
    FINISHED = "Finished the whole exercise."


class TransportType(Enum):
    STDIO = "stdio"
    HTTP = "http"


@dataclass
class ExecutionResult:
    stdout: str
    stderr: str
    status: ExitStatus


@dataclass
class AssertOutput:
    code_check: str
    status: ExitStatus
    stderr: str
