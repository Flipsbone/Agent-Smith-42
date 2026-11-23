import sys
from agent_common import SWEBenchTaskInput, run_agent
from agent_swebench.agent_swebench import SWEBenchAgent
from agent_swebench.docker import SWEBenchDockerManager

if __name__ == "__main__":
    sys.exit(
        run_agent(
            agent_cls=SWEBenchAgent,
            task_model=SWEBenchTaskInput,
            mcp_script="../mcp_tools_swebench.py",
            max_tokens=5000,
            output_token_limit=10000,
            docker_cls=SWEBenchDockerManager,
        )
    )
