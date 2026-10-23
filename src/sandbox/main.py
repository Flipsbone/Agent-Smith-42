from src.models import SandboxConfig
from src.sandbox.sandbox import Sandbox


def main() -> None:

    sand_config = SandboxConfig()
    s = Sandbox(sand_config)

    code = """
a = 1
print(a)
# print(b)
a += 21
    """
    output = s.execute_code(code)
    print(output)


if __name__ == "__main__":
    # try:
    main()
    # except BaseException as e:
    #     print("Actually in main")
    #     print(e)
