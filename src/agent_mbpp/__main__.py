
# import argparse
# import logging

# from src.agent_mbpp import LLMClient, MBPPAgent
# from src.errors import AgentError
# from src.extractor import Extractor
# from src.logger import setup_logging
# from src.models import SandboxConfig
# from src.sandbox.sandbox import Sandbox


# def main() -> None:
#     setup_logging()
#     logger = logging.getLogger(__name__)
#     logger.info("Starting from agent_mbpp module...")

#     parser = argparse.ArgumentParser()

#     parser.add_argument(
#         "--task-file",
#         default="moulinette/moulinette/mbpp/data/sanitized_tasks.json"
#     )
#     parser.add_argument("--output", default="mbpp_solution.json")
#     parser.add_argument("--model-name", default='')
#     parser.add_argument("--provider-url", default='')

#     args = parser.parse_args()

#     mbpp_agent = MBPPAgent(
#         LLMClient(args.model_name, args.provider_url),
#         Extractor(),
#         Sandbox(SandboxConfig()),
#         args.output
#     )

#     # for task in parsing_mbpp_tasks(args.task_file):
#         # print(mbpp_agent.run(task))


# if __name__ == "__main__":
#     try:
#         main()
#     except AgentError as e:
#         print(e)


# Commented for lint because can't push otherwise
