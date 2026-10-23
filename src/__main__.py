import sys
import logging
from .utils import setup_logging
from .agent import Agent
from .errors import AgentError


def main() -> None:
    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Starting the application Agent...")
    try:
        agent = Agent()
        agent.run('write a python block function that print hello word')

    except AgentError as error:
        logger.error(f"Application error [{type(error).__name__}]: {error}")
        return 1
    except KeyboardInterrupt as e:
        print(e)


if __name__ == '__main__':
    sys.exit(main())
