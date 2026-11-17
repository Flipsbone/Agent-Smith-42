from pathlib import Path
from typing import Generic, TypeVar
from pydantic import ValidationError

from agent_common.errors import ParsingError
from pydantic import BaseModel

TaskT = TypeVar("TaskT", bound=BaseModel)


class TaskParser(Generic[TaskT]):
    def __init__(self, model_cls: type[TaskT]) -> None:
        self.model_cls: type[TaskT] = model_cls

    def load(self, file: str) -> TaskT:
        try:
            task_file = Path(file)
            task_file.parent.mkdir(parents=True, exist_ok=True)
            with open(task_file, encoding="utf-8") as tasks:
                return self.model_cls.model_validate_json(tasks.read())

        except (OSError, PermissionError) as e:
            raise ParsingError(f"Error occurs with file {file}: {e}.")

        except ValidationError as e:
            raise ParsingError(f"Invalid MBPP task file {file}: {e}.")
