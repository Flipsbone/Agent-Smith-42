
from re import Pattern, compile, DOTALL


class Format():
    pass


class Extractor:
    def __init__(self) -> None:
        self.pattern: Pattern = compile(r".*?```python\s*(.*?)\s*```", DOTALL)

    def detect_format(self) -> Format:
        return Format()

    def extract(self, answer: str) -> str:
        if not answer:
            return ""

        m = self.regex.match(answer).groups()

        if m:
            return m[0]

        return ""


if __name__ == "__main__":
    extractor = Extractor()
    extractor.extract(
        """Thought: I need to inspect the file.

        ```python
        result = read_file(filepath="/testbed/main.py")
        print(result)
        ```
        <end_code>"""
        )
