import sys
import argparse
import logging

from src.agent_mbpp import LLMClient, MBPPAgent
from src.extractor.extractor import Extractor
from src.sandbox.sandbox import Sandbox
from src.errors import AgentError
from src.logger import setup_logging
from src.parsers import (
    SandboxConfigManager,
    parsing_mbpp_tasks
)


def main() -> int:
    mbpp_agent = None
    try:
        setup_logging()
        logger = logging.getLogger(__name__)
        logger.info("Starting the application Agent...")
        parser = argparse.ArgumentParser(
            description=" Lunch agent MBPP...")
        parser.add_argument(
            "--task-file", required=True, help="path to task file")
        parser.add_argument(
            "--output", required=True, help="path to output file")
        parser.add_argument(
            "--model-name",
            help="model Name LLM",
            default="openrouter/free")
        parser.add_argument(
            "--provider-url",
            help="URL API",
            default="https://openrouter.ai/api/v1/chat/completions")
        args = parser.parse_args()

        client = LLMClient(model=args.model_name, url=args.provider_url)
        extractor = Extractor()
        config_manager = SandboxConfigManager("../configs/sandbox_config.json")
        sandbox_config = config_manager.get_config()
        sandbox = Sandbox(sandbox_config)

        mbpp_agent = MBPPAgent(
            client=client,
            extractor=extractor,
            sandbox=sandbox,
            output_file=args.output
        )

        for task in parsing_mbpp_tasks(args.task_file):
            output = mbpp_agent.run(task)
            logger.info(output)
            mbpp_agent.save_solution(output)

        return 0

    except AgentError as error:
        logger.error(f"Application error [{type(error).__name__}]: {error}")
        return 1
    except KeyboardInterrupt:
        logger.warning("Manual interruption by the user.")
        return 130
    finally:
        try:
            if mbpp_agent and mbpp_agent.client and mbpp_agent.client.session:
                mbpp_agent.client.session.close()
        except AttributeError:
            pass


if __name__ == "__main__":
    sys.exit(main())
