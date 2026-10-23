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

    tests = {
        # 1. Standard Python code block
        "Standard code block": """
```python
print("Hello World")
```
""",

        # 2. Text before and after the code
        "With reasoning": """
Thought: I need to inspect the file.

```python
result = print('read_file(filepath="/testbed/main.py")')
print(result)
```
<end_code>
""",

        # 3. Multiple Python code blocks
        "Multiple code blocks": """
```python
x = 10
```

Some explanation.

```python
print(x)
```
""",

        # 4. Raw code without Markdown formatting
        "Raw code": """
result = read_file(filepath="/testbed/main.py")
print(result)
""",

        # 5. Markdown code block without a language identifier
        "No language identifier": """
```
print("Hello")
```
""",

        # 6. Python code block with uppercase language identifier
        "Uppercase Python": """
```Python
print("Hello")
```
""",

        # 7. Malformed Python code block
        "Missing newline": """
```pythonprint("Hello")
```
""",

        # 8. Empty Python code block
        "Empty code block": """
```python
```
""",

        # 9. Unclosed Python code block
        "Unclosed code block": """
```python
print("Hello")
""",

        # 10. Python code block with extra whitespace and blank lines
        "Extra whitespace and blank lines": """
Thought: Let's solve this.

```python

    x = 42

    print(x)

```

Done.
"""}

    for name, answer in tests.items():
        result = extractor.extract_code(answer)
        print(f"\n{name}: {result!r}")
        if result:
            exec(result)
