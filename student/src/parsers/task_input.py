
from pathlib import Path

from pydantic import ValidationError

from src.errors import ParsingError
from src.models import MBPPTaskInput


def parsing_mbpp_tasks(file: str) -> MBPPTaskInput:
    try:
        task_file = Path(file)
        task_file.parent.mkdir(parents=True, exist_ok=True)
        with open(task_file, encoding='utf-8') as tasks:
            return MBPPTaskInput.model_validate_json(tasks.read())
    except (OSError, PermissionError) as e:
        raise ParsingError(f"Error occurs with file {file}: {e}.")
    except ValidationError as e:
        raise ParsingError(f"Invalid MBPP task file {file}: {e}.")


if __name__ == "__main__":
    task = "cache/mbpp_task.json"
    mbpp_task = parsing_mbpp_tasks(task)
    print(mbpp_task.model_dump_json(indent=4))
    # tasks = "moulinette/moulinette/mbpp/data/sanitized_tasks.json"
    # mbpp_tasks = parsing_mbpp_tasks(tasks)
    # print(mbpp_tasks[426].model_dump_json(indent=4))
