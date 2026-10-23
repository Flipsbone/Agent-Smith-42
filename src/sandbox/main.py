from src.models import SandboxConfig
from src.sandbox.sandbox import Sandbox


def main():

    sand_config = SandboxConfig()
    s = Sandbox(sand_config)
    code = """
print(len("Hello world"))
    """
    s.execute_code(code)

if __name__ == "__main__":
    # try:
        main()
    # except BaseException as e:
        # print(e)