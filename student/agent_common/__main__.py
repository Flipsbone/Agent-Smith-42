import asyncio
from collections.abc import Callable
import logging

from agent_common.agent_abc import Agent
from agent_common.client_protocol import Client
from agent_common.errors import AgentError
from agent_common.extractor import Extractor
from agent_common.logger.config_logging import setup_logging
from agent_common.parser import CLIParser, TaskParser
from agent_common.parser.task_parser import TaskT
from sandbox import (
    Sandbox,
    SandboxConfigManager,
    TransportData,
    TransportType,
)


def create_sandbox(mcp_script: str) -> Sandbox:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    config = SandboxConfigManager(
        "../configs/sandbox_template.json").get_config()
    sandbox = Sandbox(config)
    transport = TransportData(
        TransportType.STDIO,
        f"python {mcp_script}")
    loop.run_until_complete(sandbox.setup(transport))
    return sandbox


def run_agent(
        agent_cls: type[Agent[TaskT]],
        client_cls: Callable[..., Client],
        task_model: type[TaskT],
        mcp_script: str) -> int:

    setup_logging()
    logger = logging.getLogger(__name__)
    client = None

    try:
        args = CLIParser().parse()
        task = TaskParser(task_model).load(args.task_file)
        client = client_cls(model=args.model_name, url=args.provider_url)
        sandbox = create_sandbox(mcp_script)

        agent = agent_cls(
            client=client,
            extractor=Extractor(),
            sandbox=sandbox,
            output_file=args.output,
        )

        solution = agent.run(task)
        logger.info(solution)
        return 0

    except AgentError as error:
        logger.error(f"Application error [{type(error).__name__}]: {error}")
        return 1
    except KeyboardInterrupt:
        logger.warning("Manual interruption by the user.")
        return 130
    finally:
        if client is not None:
            session = getattr(client, "session", None)
            if session is not None:
                session.close()
