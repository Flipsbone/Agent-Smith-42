import logging
import sys

from .errors import AgentError
from .extractor.extractor import Extractor
from .logger import setup_logging
from .parsers import (
    parsing_mbpp_tasks,
    load_sandbox_config
)
from .sandbox.sandbox import Sandbox
from .agent_mbpp import MBPPAgent, LLMClient


def main() -> int:
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Starting the application Agent...")
    sandbox_cfg = load_sandbox_config("configs/sandbox_config.json")

    try:
        tasks_file = "moulinette/moulinette/mbpp/data/sanitized_tasks.json"
        tasks = parsing_mbpp_tasks(tasks_file)
        agent = MBPPAgent(
            LLMClient(), Extractor(), Sandbox(sandbox_cfg), "solution.json"
        )

        output = agent.run(tasks[98])  # between 0 and 426
        print("result for task =", output.model_dump_json(indent=4))

        agent.client.session.close()

        return 0

    except AgentError as error:
        logger.error(f"Application error [{type(error).__name__}]: {error}")
        return 1

    except KeyboardInterrupt:
        logger.warning("Manual interruption by the user.")
        agent.client.session.close()
        return 130


if __name__ == '__main__':
    sys.exit(main())
