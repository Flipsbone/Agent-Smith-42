from enum import Enum, auto


class Role(str, Enum):
    SYSTEM = auto()
    USER = auto()
    ASSISTANT = auto()
