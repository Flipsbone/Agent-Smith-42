

from srcs.sandbox.sandbox import Sandbox


def main():

    s = Sandbox()
    code = """
print(len("Hello world"))
    """
    s.execute_code(code)

if __name__ == "__main__":
    try:
        main()
    except BaseException as e:
        print(e)