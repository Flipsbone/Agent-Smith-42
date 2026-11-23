import sys
from agent_common import MBPPTaskInput, run_agent
from agent_mbpp.agent_mbpp import MBPPAgent

if __name__ == "__main__":
    sys.exit(
        run_agent(
            agent_cls=MBPPAgent,
            task_model=MBPPTaskInput,
            mcp_script="../mcp_tools_mbpp.py",
            max_tokens=1000,
            output_token_limit=1500,
        )
    )
