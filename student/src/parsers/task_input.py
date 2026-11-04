
import logging
from json import JSONDecodeError, load

from pydantic import ValidationError

from src.errors import ParsingError
from src.models import MBPPTaskInput

logger = logging.getLogger(__name__)


def parsing_mbpp_tasks(file: str) -> list[MBPPTaskInput]:
    mbpp_task_list: list[MBPPTaskInput] = []

    try:
        with open(file, encoding='utf-8') as f:
            file_content = load(f)
    except (OSError, JSONDecodeError) as e:
        raise ParsingError(f"Error occurs with file {file}: {e}.")

    if not file_content:
        raise ParsingError(f"File {file} is empty.")

    if isinstance(file_content, dict):
        file_content = [file_content]
    elif not isinstance(file_content, list):
        raise ParsingError(
            f"Expected a task object or a list of tasks in {file}."
        )

    for task in file_content:
        try:
            mbpp_task = MBPPTaskInput.model_validate(task)
            mbpp_task_list.append(mbpp_task)
        except ValidationError as e:
            logger.warning("Invalid MBPP task: %s", e)

    if not mbpp_task_list:
        raise ParsingError(f"No valid mbpp task in {file}.")

    return mbpp_task_list


if __name__ == "__main__":
    tasks = "moulinette/moulinette/mbpp/data/sanitized_tasks.json"
    mbpp_tasks = parsing_mbpp_tasks(tasks)
    print(mbpp_tasks[426].model_dump_json(indent=4))
