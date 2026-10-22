
from src.agent import Agent


def main() -> None:
    agent = Agent()
    agent.run('write a python block function that print hello word')


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt as e:
        print(e)
