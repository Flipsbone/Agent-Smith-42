import sys

from agent_common import SWEBenchTaskInput, run_agent

from agent_swebench.agent_swebench import SWEBenchAgent
from agent_swebench.docker import SWEBenchDockerManager
from agent_swebench.llm_client import LLMClient

if __name__ == "__main__":
    sys.exit(
        run_agent(
            agent_cls=SWEBenchAgent,
            client_cls=LLMClient,
            task_model=SWEBenchTaskInput,
            mcp_script="../mcp_tools_swebench.py",
            docker_cls=SWEBenchDockerManager
        )
    )
