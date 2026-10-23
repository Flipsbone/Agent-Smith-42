from src.models import SandboxConfig
from src.sandbox.sandbox import Sandbox


def main():

    sand_config = SandboxConfig()
    s = Sandbox(sand_config)
    output = ""
    code = """
import random
a = 0
a += 1
    """
    output += str(s.execute_code(code))
    code = """
a += 15
    """
    output += str(s.execute_code(code))

    code = """
print(a)
    """
    output += str(s.execute_code(code))
    print("\n===============")
    print(output)
    print("===============\n")
    print("All is working well")

if __name__ == "__main__":
    # try:
        main()
    # except BaseException as e:
    #     print("Actually in main")
    #     print(e)