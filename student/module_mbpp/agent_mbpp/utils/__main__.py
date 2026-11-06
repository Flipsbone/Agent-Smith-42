import logging
import sys
import json

from src.agent_mbpp import LLMClient, MBPPAgent
from src.errors import AgentError
from src.extractor.extractor import Extractor
from src.logger import setup_logging
from src.parsers import (
    SandboxConfigManager
)
from src.sandbox.sandbox import Sandbox
from src.models import MBPPTaskInput


def main() -> int:
    try:
        setup_logging()
        logger = logging.getLogger(__name__)
        logger.info("Starting the application Agent...")
        config_manager = SandboxConfigManager("../configs/sandbox_config.json")
        sandbox_cfg = config_manager.get_config()

        tasks_file = (
            "../moulinette/moulinette/mbpp/data/sanitized_tasks.json"
        )
        with open(tasks_file, encoding="utf-8") as tasks_stream:
            tasks = json.load(tasks_stream)
        task = MBPPTaskInput.model_validate(tasks[42])
        agent = MBPPAgent(
            LLMClient(), Extractor(), Sandbox(sandbox_cfg), "solution.json"
        )
        output = agent.run(task)
        agent.save_solution(output)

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
