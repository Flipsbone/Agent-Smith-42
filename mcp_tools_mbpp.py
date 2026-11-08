from fastmcp import FastMCP

mcp = FastMCP("MCP_Server")

@mcp.tool
def run_tests(code: str, test_list: list[str]) -> str:
    """Executes given code against provided assertions.

    Args:
        code (str): The Python source code to execute.
        test_list (list[str]): List of assertion strings to evaluate.

    Returns:
        bool: True if all assertions pass. False if any assertion fails.
    """
    env = {}
    try:
        exec(code, env)
    except Exception:
        return "False"
    try:
        for test in test_list:
            exec(test, env)
    except Exception:
        return "False"
    return "True"