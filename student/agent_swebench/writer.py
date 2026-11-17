from agent_common import Message, Role, SWEBenchTaskInput


class Writer:
    """Builds the messages used by the SWE-bench agent."""

    @classmethod
    def system(cls, tools_doc: str) -> Message:
        return cls._msg(
            Role.SYSTEM,
            "You are an autonomous software engineering agent. You must fix a "
            "GitHub issue in a Python repository (SWE-bench task).\n\n"
            "How you work\n\n"
            "You work in a loop. At each turn, reply with exactly ONE "
            "```python code block. It is executed in a sandbox, and you "
            "receive stdout and stderr as an observation. Tools are Python "
            "functions that you call from inside this block. If your code "
            "fails, read the error, fix it and retry.\n\n"
            "Workflow\n\n"
            "1. Explore: locate the files and code related to the issue.\n"
            "2. Reproduce: run a small script showing the bug, if feasible.\n"
            "3. Fix: make the smallest change that resolves the root cause.\n"
            "4. Verify: re-run your script or the relevant tests.\n"
            "5. Finish: call final_answer(patch) with the complete patch.\n\n"
            "Rules\n\n"
            "- Never guess file contents or invent execution results; inspect first.\n"
            "- Keep changes minimal; do not modify unrelated code or existing tests.\n"
            "- Do not call final_answer before you have verified the fix.\n"
            "- Outside the code block, write at most one short sentence of reasoning.\n\n"
            f"Available tools:\n{tools_doc}",
        )

    @classmethod
    def task(cls, task: SWEBenchTaskInput) -> Message:
        return cls._msg(
            Role.USER,
            f"# Task: {task.instance_id}\n"
            f"Repository: {task.repo}\n\n"
            f"## Issue\n{task.problem_statement}\n\n"
            f"## Hints\n{task.hints_text}",
        )

    @classmethod
    def observation(cls, stdout: str) -> Message:
        return cls._msg(
            Role.USER,
            f"Observation:\n```\n{stdout}\n```",
        )

    @classmethod
    def crash(cls, stderr: str, stdout: str = "") -> Message:
        content = (
            "Observation: your code raised an error.\n"
            f"stderr:\n```\n{stderr}\n```\n"
        )
        if stdout:
            content += f"stdout:\n```\n{stdout}\n```\n"
        content += "Fix it and retry."
        return cls._msg(Role.USER, content)

    @classmethod
    def no_answer(cls) -> Message:
        return cls._msg(
            Role.USER,
            "Observation: your previous response was empty. "
            "Reply with one ```python code block.",
        )

    @classmethod
    def no_code(cls) -> Message:
        return cls._msg(
            Role.USER,
            "Observation: no ```python code block was found. "
            "Reply with exactly one ```python code block.",
        )

    @classmethod
    def no_output(cls) -> Message:
        return cls._msg(
            Role.USER,
            "Observation: the code ran without errors but printed nothing. "
            "Continue, or call final_answer(...) if the fix is verified.",
        )

    @staticmethod
    def _msg(role: Role, content: str) -> Message:
        return Message(role=role, content=content)
