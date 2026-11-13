import logging

from sandbox import Sandbox, SandboxConfigManager

from agent_common import Extractor, SWEBenchTaskInput
from agent_common import setup_logging, parse_tasks, parse_arguments
from agent_swebench.llm_client import LLMClient
from agent_swebench.agent_swebench import SWEBenchAgent


SANDBOX_FILE = "../configs/sandbox_template.json"


def main() -> None:

    setup_logging()
    logger = logging.getLogger(__name__)
    logger.info("Starting the application Agent...")

    args = parse_arguments()

    client = LLMClient(model=args.model_name, url=args.provider_url)

    extractor = Extractor()

    config_manager = SandboxConfigManager(SANDBOX_FILE)
    sandbox_config = config_manager.get_config()
    sandbox = Sandbox(sandbox_config)

    task = parse_tasks(args.task_file, SWEBenchTaskInput)

    agent = SWEBenchAgent(client, extractor, sandbox, args.output)

    if isinstance(task, SWEBenchTaskInput):
        agent.run(task)


if __name__ == "__main__":
    main()
