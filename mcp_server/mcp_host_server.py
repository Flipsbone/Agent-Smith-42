from fastmcp import FastMCP

mcp = FastMCP("MCP_Server")

@mcp.tool
def greet(name: str) -> str:
    return f"Hello, {name}!"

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



if __name__ == "__main__":
    # mcp.run() #actually by stdio
    mcp.run(transport="http", port=8080) #by https
    # code = """
# def add(a: int, b: int):
    # return (a + b)
# """
# 
    # t1 = "assert add(1, 2) == 3"
    # t2 = "assert add(0, 0) == 0"
    # t3 = "assert add(2, 4) == 6"
# 
    # print(run_tests(
        # code,
        # [t1, t2, t3]
    # ))