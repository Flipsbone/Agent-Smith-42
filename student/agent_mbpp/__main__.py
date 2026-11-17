import sys

from agent_common.__main__ import run_agent
from agent_common.models import MBPPTaskInput
from agent_mbpp.agent_mbpp import MBPPAgent
from agent_mbpp.llm_client import LLMClient

if __name__ == "__main__":
    sys.exit(
        run_agent(
            agent_cls=MBPPAgent,
            client_cls=LLMClient,
            task_model=MBPPTaskInput,
            mcp_script="../mcp_tools_mbpp.py",
        )
    )
