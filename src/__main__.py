import logging
import sys

from .agent import Agent
from .agent.llm_client import LLMClient
from .errors import AgentError
from .extractor.extractor import Extractor
from .logger import setup_logging
from .parsers.sandbox_config_parser import load_sandbox_config_from_json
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
    sandbox_cfg = load_sandbox_config_from_json("configs/sandbox_config.json")

    try:
        agent = Agent(LLMClient(), Extractor(), Sandbox(sandbox_cfg))
        agent.run(
            "Calculate 5 + 5, then add 5 to the result, and call "
            "final_answer() when you are finished.")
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
