from enum import Enum, auto


class Status(Enum):
    NEW_LOOP = auto()
    NO_ANSWER = auto()
    NO_CODE = auto()
    NO_OUTPUT = auto()
    CRASH = auto()
    OUTPUT = auto()
    FINISHED = auto()
    LLM_ERROR = auto()
