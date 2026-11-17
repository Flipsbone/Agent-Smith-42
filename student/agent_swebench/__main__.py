import asyncio
import logging
import sys

from agent_common import (
    AgentError,
    Extractor,
    SWEBenchTaskInput,
    parse_arguments,
    parse_tasks,
    setup_logging,
)

from agent_swebench.agent_swebench import SWEBenchAgent
from agent_swebench.llm_client import LLMClient
from sandbox import Sandbox, SandboxConfigManager, TransportData, TransportType

SANDBOX_FILE = "../configs/sandbox_template.json"


def main() -> int:
    agent = None

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Starting the application Agent...")

    try:
        args = parse_arguments()

        client = LLMClient(model=args.model_name, url=args.provider_url)

        extractor = Extractor()

        sandbox = Sandbox(SandboxConfigManager(SANDBOX_FILE).get_config())

        transport = TransportData(
            TransportType.STDIO, "python ../mcp_tools_swebench.py"
        )
        loop.run_until_complete(sandbox.setup(transport))

        task = parse_tasks(args.task_file, SWEBenchTaskInput)

        agent = SWEBenchAgent(client, extractor, sandbox, args.output)

        if isinstance(task, SWEBenchTaskInput):
            agent.run(task)
        return 0
    except AgentError as error:
        logger.error(f"Application error [{type(error).__name__}]: {error}")
        return 1
    except KeyboardInterrupt:
        logger.warning("Manual interruption by the user.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
