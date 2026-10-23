from src.models import SandboxConfig
from src.sandbox.sandbox import Sandbox, SandboxOutput


def main():

    sand_config = SandboxConfig()
    s = Sandbox(sand_config)

    code = """
a = 1
print(a)
    """
    output: SandboxOutput | str = s.execute_code(code)
    if isinstance(output, SandboxOutput):
        print(output.stdout)
    else:
         print(f"Error in execution occured, send the error to AI: {output}")

if __name__ == "__main__":
    # try:
        main()
    # except BaseException as e:
    #     print("Actually in main")
    #     print(e)