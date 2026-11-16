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
