import sys
import logging

from .agent import Agent
from .errors import AgentError
from .logger import setup_logging

from .parsing.task_input import parsing_mbpp_tasks
from .extractor.extractor import Extractor
from .agent.llm_client import LLMClient
from .sandbox.sandbox import Sandbox


def main() -> int:
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Starting the application Agent...")

    try:
        agent = Agent(LLMClient(), Extractor(), Sandbox())

        agent.run(
            "Calculate 5 + 5, then add 5 to the result, and call "
            "final_answer() when you are finished.")
        return 0

    except AgentError as error:
        logger.error(f"Application error [{type(error).__name__}]: {error}")
        return 1

    except KeyboardInterrupt:
        logger.warning("Manual interruption by the user.")
        return 130


if __name__ == '__main__':
    sys.exit(main())
