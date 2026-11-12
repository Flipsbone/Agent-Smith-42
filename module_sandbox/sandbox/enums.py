from dataclasses import dataclass
from enum import Enum


class TransportType(Enum):
    STDIO = "stdio"
    HTTP = "http"


@dataclass
class TransportData:
    type: TransportType
    data: str


class ExitStatus(Enum):
    VALID = "No error occurs."
    CRASH = "Error occurs"
    FINISHED = "Finished the whole exercise"


@dataclass
class AssertOutput:  # make sure if it still important to have that dataclass because llm make our assert # noqa: E501
    code_check: str
    status: ExitStatus
    stderr: str
