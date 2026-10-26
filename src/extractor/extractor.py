import logging
from re import Pattern, compile, DOTALL
from textwrap import dedent

logger = logging.getLogger(__name__)


class Extractor:
    def __init__(self) -> None:
        self.pattern: Pattern[str] = compile(r"```python\n(.*?)```", DOTALL)

    def extract_code(self, answer: str) -> str | None:
        groups = self.pattern.search(answer)
        # findall() to search all in case of multiple patterns found

        if not groups:
            return None

        code = groups.group(1)  # group(1) return only content in (.*?)
        return dedent(code).strip()  # used to remove unexpected indent/ws


if __name__ == "__main__":
    extractor = Extractor()

    tests = {"Standard code block": "```python\nprint('Hello World')```"}

    for name, answer in tests.items():
        result = extractor.extract_code(answer)
        print(f"\n{name}: {result!r}")
        if result:
            exec(result)
