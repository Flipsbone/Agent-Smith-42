from agent_common import Role, SWEBenchTaskInput, TextMessage


class Writer:
    """Builds the messages used by the SWE-bench agent."""

    @classmethod
    def system(cls, tools_doc: str) -> TextMessage:
        return cls._msg(
            Role.SYSTEM,
            "You are an autonomous software engineering agent. You must fix a "
            "GitHub issue in a Python repository (SWE-bench task).\n\n"
            "Output format and execution rules\n\n"
            "- At every turn, output exactly one ```python code block and "
            "nothing outside it. The block is executed in a sandbox.\n"
            "- Do not write import or from statements or access the "
            "repository through unlisted functions or APIs. Use only the "
            "exposed tools to inspect and change the repository.\n"
            "- Every tool call must be inside print(...), so its result is "
            "visible in the observation. For example: "
            "print(read_file(filepath='path/to/file.py')). If you need to "
            "keep a result, use print(result := get_patch()).\n"
            "- Use only the listed tools, print, and final_answer. Wrap "
            "final_answer(...) in print(...) as well.\n"
            "- If execution fails, use the error in the observation to fix "
            "your next Python block.\n\n"
            "Workflow\n\n"
            "1. Explore: locate the files and code related to the issue.\n"
            "2. Reproduce: run a small script showing the bug, if feasible.\n"
            "3. Fix: make the smallest change that resolves the root cause.\n"
            "4. Verify: re-run your script or the relevant tests and inspect "
            "their printed results.\n"
            "5. Finish: retrieve and print the complete patch, then call "
            "print(final_answer(patch)) only after verifying the fix.\n\n"
            "Rules\n\n"
            "- Never guess file contents or invent execution results.\n"
            "- Keep changes minimal.\n"
            "- Do not call final_answer before you have verified the fix.\n\n"
            "Available tools:\nTo have the tool result,"
            f"you must call it in a print\n{tools_doc}",
        )

    @classmethod
    def task(cls, task: SWEBenchTaskInput) -> TextMessage:
        return cls._msg(
            Role.USER,
            f"# Task: {task.instance_id}\n"
            f"Repository: {task.repo}\n\n"
            f"## Issue\n{task.problem_statement}\n\n"
            f"## Hints\n{task.hints_text}",
        )

    @classmethod
    def observation(cls, stdout: str) -> TextMessage:
        return cls._msg(
            Role.USER,
            f"Observation:\n```\n{stdout}\n```",
        )

    @classmethod
    def crash(cls, stderr: str, stdout: str = "") -> TextMessage:
        content = (
            "Observation: your code raised an error.\n"
            f"stderr:\n```\n{stderr}\n```\n"
        )
        if stdout:
            content += f"stdout:\n```\n{stdout}\n```\n"
        content += (
            "Fix it and retry. Reply with exactly one ```python code block, "
            "do not use imports, and wrap every tool call in print(...)."
        )
        return cls._msg(Role.USER, content)

    @classmethod
    def no_answer(cls) -> TextMessage:
        return cls._msg(
            Role.USER,
            "Observation: your previous response was empty. "
            "Reply with exactly one ```python code block, no imports, and "
            "wrap every tool call in print(...).",
        )

    @classmethod
    def no_code(cls) -> TextMessage:
        return cls._msg(
            Role.USER,
            "Observation: no ```python code block was found. "
            "Reply with exactly one ```python code block, no imports, and "
            "wrap every tool call in print(...).",
        )

    @classmethod
    def no_output(cls) -> TextMessage:
        return cls._msg(
            Role.USER,
            "Observation: the code ran without errors but printed nothing. "
            "Reply with exactly one ```python code block and no imports. "
            "Wrap every tool call in print(...) so its result is visible. "
            "Continue, or print(final_answer(patch)) if the fix is verified."
        )

    @staticmethod
    def _msg(role: Role, content: str) -> TextMessage:
        return TextMessage(role=role, content=content)
