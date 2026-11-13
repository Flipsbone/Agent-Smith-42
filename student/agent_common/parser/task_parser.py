from typing import Type
from pathlib import Path
from pydantic import ValidationError

from agent_common.models import MBPPTaskInput, SWEBenchTaskInput
from agent_common.errors import ParsingError


def parse_tasks(
        file: str,
        task_input_model: Type[MBPPTaskInput] | Type[SWEBenchTaskInput]
        ) -> MBPPTaskInput | SWEBenchTaskInput:
    try:
        task_file = Path(file)

        task_file.parent.mkdir(parents=True, exist_ok=True)
        with open(task_file, encoding='utf-8') as tasks:
            return task_input_model.model_validate_json(tasks.read())

    except (OSError, PermissionError) as e:
        raise ParsingError(f"Error occurs with file {file}: {e}.")

    except ValidationError as e:
        raise ParsingError(f"Invalid MBPP task file {file}: {e}.")
