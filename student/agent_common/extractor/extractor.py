import logging
from re import DOTALL, Pattern, compile
from textwrap import dedent

logger = logging.getLogger(__name__)


class Extractor:
    def __init__(self) -> None:
        self.pattern: Pattern[str] = compile(r"```python\n(.*?)```", DOTALL)

    def extract_code(self, answer: str) -> str:
        if not answer:
            return ''
        groups = self.pattern.search(answer)

        if not groups:
            return ''

        code = groups.group(1)
        return dedent(code).strip()
