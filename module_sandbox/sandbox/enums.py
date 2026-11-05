from dataclasses import dataclass
from enum import Enum


class ExitStatus(Enum):
    VALID = "No error occurs."
    CRASH = "Error occurs"
    FINISHED = "Finished the whole exercise"


@dataclass
class AssertOutput:
    code_check: str
    status: ExitStatus
    stderr: str
