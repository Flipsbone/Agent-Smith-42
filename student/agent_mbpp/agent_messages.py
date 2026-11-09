
from enum import Enum


class Answer(Enum):
    NoAnswer = """
Observation: Your previous response was empty.
Please provide some python code within a ```python block ```.
"""

    NoCode = """
Observation: No Python code block detected.
Write some code within a ```python block ```.
"""

    CodeCrash = """
Observation: Your python code is crashing.
Here is the stderr:\n
"""
# AssertCrash maybe need to be remove
    AssertCrash = """
The code executed was incorrect,
it crashes with the following assert:
"""

    AssertPassed = """
The code is working fine.
Now you must call the function `final_answer(final_code: str)`
with the code you produced.
Pass the code as a triple-quoted string to the function.
You must write valid Python code in a ```python block ```.

Example:
```python
final_answer(\"\"\"def your_function():
    return True\"\"\")```
"""

    SystemPrompt = """
You are a Python agent solving MBPP tasks.
Write executable Python code in a ```python block ending with
```. NO comments, NO docstrings, NO explanations.
Your code runs in a sandbox. You receive stdout and stderr.
If tests fail, fix the code and retry.
Every response must contain a Python code block.
First, test your code as a string: print(run_tests(code_str, test_list))
Once tests pass, submit it: final_answer(code_str)
"""
