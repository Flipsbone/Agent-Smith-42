import sys
import logging
# import asyncio
import argparse

from sandbox import Sandbox, SandboxConfigManager
# , TransportType

from agent_mbpp.agent_mbpp import MBPPAgent
from agent_mbpp.llm_client import LLMClient
from agent_mbpp.errors.exceptions import AgentError
from agent_mbpp.extractor.extractor import Extractor
from agent_mbpp.logger.config_logging import setup_logging
from agent_mbpp.models.task_input import parsing_mbpp_tasks
from mcp_serveur import MCPStdioClient  # adapt when server will be creat


def main() -> int:
    mbpp_agent = None
    # loop = asyncio.new_event_loop()
    # asyncio.set_event_loop(loop)
    setup_logging()
    logger = logging.getLogger(__name__)
    try:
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
        config_manager = SandboxConfigManager(
            "../configs/sandbox_template.json")
        sandbox_config = config_manager.get_config()
        sandbox = Sandbox(sandbox_config)
        mcp_client = MCPStdioClient("python mcp_tools_mbpp.py")  # MAKE SURE THE FILE EXIST IF NOT RAISE AN ERREUR MCPCLIENT  # noqa: E501
        try:
            # transport = TransportType.STDIO
            # loop.run_until_complete(sandbox.setup(transport))
            sandbox.retrieve_tools(mcp_client)
            mbpp_agent = MBPPAgent(
                client=client,
                extractor=extractor,
                sandbox=sandbox,
                output_file=args.output
            )

            task = parsing_mbpp_tasks(args.task_file)
            solution = mbpp_agent.run(task)
            logger.info(solution)
            mbpp_agent.save_solution(solution)
            return 0
        finally:
            mcp_client.close()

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
