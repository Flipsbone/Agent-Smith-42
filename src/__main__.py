import sys
import logging
# from tqdm import tqdm

from .errors import AgentError
from .extractor import Extractor
from .logger import setup_logging
from .sandbox.sandbox import Sandbox
from .agent import MBPPAgent, LLMClient
from .parsing import parsing_mbpp_tasks


def main() -> int:
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Starting the application Agent...")

    try:
        tasks_file = "moulinette/moulinette/mbpp/data/sanitized_tasks.json"
        tasks = parsing_mbpp_tasks(tasks_file)
        agent = MBPPAgent(LLMClient(), Extractor(), Sandbox())

        for task in tasks:
            agent.run(task)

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
