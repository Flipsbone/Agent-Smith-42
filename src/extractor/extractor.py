import logging
from re import DOTALL, Pattern, compile
from textwrap import dedent

logger = logging.getLogger(__name__)


class Extractor:
    def __init__(self) -> None:
        self.pattern: Pattern[str] = compile(r"```python\n(.*?)```", DOTALL)

    def extract_code(self, answer: str | None) -> str | None:
        if not answer:
            return None
        groups = self.pattern.search(answer)

        if not groups:
            return None

        code = groups.group(1)
        return dedent(code).strip()


if __name__ == "__main__":
    extractor = Extractor()

    tests = {"Standard code block": "```python\nprint('Hello World')```"}

    for name, answer in tests.items():
        result = extractor.extract_code(answer)
        print(f"\n{name}: {result!r}")
        if result:
            exec(result)
