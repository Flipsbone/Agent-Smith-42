from enum import Enum


class Prompt(Enum):

    SystemPrompt = (
        "detailed thinking off\n"
        "/no_think\n"
        "You are an autonomous Python agent solving MBPP tasks.\n"
        "STRICT RULES:\n"
        "1. CODE FIRST: Do NOT think or analyze. Write ONLY your "
        "```python ... ``` code block immediately.\n"
        "2. NO explanations, NO comments, NO docstrings.\n"
        "3. Preserve exact function names and signatures.\n"
        "4. Once all tests pass, finalize by calling `final_answer(code_string)`."
    )

    TASK = (
        "Task: {definition}\n"
        "Signature:\n"
        "{signature}\n"
        "Example test:\n"
        "{test}"
    )

    CODE_BLOCK = "```python\n{code}\n```"

    NoAnswer = (
        "[FORMAT ERROR] Your previous response was empty.\n"
        "Action Required: Output ONLY a valid ```python ... ``` block."
    )

    NoCode = (
        "[FORMAT ERROR] No valid ```python ... ``` code block was found "
        "in your response.\n"
        "{context}"
        "Action Required: Output ONLY the complete ```python ... ``` "
        "code block immediately."
    )

    CodeCrash = (
        "[EXECUTION CRASH] Your Python code crashed during execution.\n"
        "Previous Code:\n```python\n{code}\n```\n"
        "Stderr:\n{stderr}\n"
        "Stdout:\n{stdout}\n"
        "Action Required: Write the corrected ```python ... ``` code block "
        "immediately without long analysis."
    )

    AssertCrash = (
        "[TEST FAILURE] Your code failed an assertion test.\n"
        "Previous Code:\n```python\n{code}\n```\n"
        "Failed Test:\n{test}\n"
        "Traceback / Error:\n{error}\n"
        "Action Required: Fix the logic and write the updated "
        "```python ... ``` code block immediately first."
    )

    AssertPassed = (
        "[SUCCESS] All assertion tests passed.\n"
        "Action Required: Submit now by outputting ONLY this exact block "
        "without modifying the code:\n"
        "```python\n"
        "final_answer({code!r})\n"
        "```"
    )

    FinalAnswerCrash = (
        "[SUBMISSION ERROR] `final_answer` was not called.\n"
        "Your algorithm ALREADY passed all tests. DO NOT rewrite it.\n"
        "Action Required: Output ONLY this exact block to finish:\n"
        "```python\n"
        "final_answer({code!r})\n"
        "```"
    )


class AgentMsg(Enum):
    MAX_ITERATIONS = "Max iterations reached without calling final_answer."
    DEFAULT_ASSERT_ERROR = "AssertionError: test condition returned False."
    CONFIG_FAILURE = "Configuration failure: {error}"


# class Answer(Enum):
#     NoAnswer = """
# Observation: Your previous response was empty.
# Please provide some python code within a ```python block ```.
# """

#     NoCode = """
# Observation: No Python code block detected.
# Write some code within a ```python block ```.
# """

#     CodeCrash = """
# Observation: Your python code is crashing.
# Here is the stderr:\n
# """

#     AssertCrash = """
# The code executed was incorrect,
# it crashes with the following assert:
# """

#     AssertPassed = """
# The code is working fine.
# Now you must call the function `final_answer(final_code: str)`
# with the code you produced.
# Pass the code as a triple-quoted string to the function.
# You must write valid Python code in a ```python block ```.

# Example:
# ```python
# final_answer(\"\"\"def your_function():
#     return True\"\"\")```
# """

#     SystemPrompt = """
# You are a Python agent solving MBPP tasks.
# Write executable Python code in a ```python block ending with
# ```. NO comments, NO docstrings, NO explanations.
# Your code runs in a sandbox. You receive stdout and stderr.
# If tests fail, fix the code and retry.
# Every response must contain a Python code block.
# """
