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
            "- The code block may contain multiple lines and multiple "
            "sequential tool calls. Wrap each tool call in its own "
            "print(...), for example: "
            "print(search_code(pattern='merge_attrs')) followed by "
            "print(read_file(filepath='xarray/core/merge.py')).\n"
            "- Do not write import or from statements or access the "
            "repository through unlisted functions or APIs. Use only the "
            "exposed tools to inspect and change the repository.\n"
            "- Every tool call must be inside print(...), so its result is "
            "visible in the observation. For example: "
            "print(read_file(filepath='path/to/file.py')). If you need to "
            "retrieve the patch, call the exposed get_patch() tool, which "
            "runs in Docker, and store its result with "
            "print(patch_text := get_patch()). Never assign to a tool name: "
            "in particular, do not write get_patch := get_patch() or "
            "get_patch = get_patch(); this overwrites the tool in your "
            "persistent namespace. Do not define a replacement for any "
            "tool. Pass the stored patch_text to final_answer.\n"
            "- Use only the listed tools, print, and final_answer. Wrap "
            "final_answer(...) in print(...) as well.\n"
            "- If execution fails, use the error in the observation to fix "
            "your next Python block.\n\n"
            "Workflow\n\n"
            "1. Explore: use ## Repository Layout and the test path in"
            " Use previous observations; do not repeat a search or read that "
            "already returned the needed information.\n"
            "2. Reproduce: if running a quick check via run_command, use the "
            "Python executable path shown in ## Environment.\n"
            "3. Fix: as soon as the root cause is clear, use edit_file (keep "
            "syntax compatible with the Python version in ## Environment) to "
            "make the smallest change.\n"
            "4. Verify: run the relevant tests and inspect their results. If "
            "a test command fails because a tool or dependency is missing, do "
            "not repeat that command or a near-identical variant; use "
            "the Python environment from ## Environment or call "
            "run_tests() to execute the full evaluation script.\n"
            "5. Finish: call the exposed get_patch() tool to retrieve the "
            "complete patch from Docker and store and print its result with "
            "print(patch_text := get_patch()). Then pass that same variable "
            "to print(final_answer(patch_text)) only after verifying the fix. "
            "Never use get_patch as a variable name.\n\n"
            "Rules\n\n"
            "- Never guess file contents or invent execution results.\n"
            "- Keep changes minimal.\n"
            "- Never call the same tool with the same arguments when the "
            "previous "
            "observation already contains its result; choose the next "
            "meaningful action instead.\n"
            "- Always read the relevant code to verify the context before "
            "editing.\n"
            "- Do not call final_answer before you have verified the fix.\n\n"
            "- Never assign to or define any exposed tool name; use distinct "
            "variable names such as patch_text for tool results.\n"
            "Available tools:\nTo have the tool result,"
            f"you must call it in a print\n{tools_doc}",
        )

    @classmethod
    def task(
        cls, task: SWEBenchTaskInput, resources: str = ""
    ) -> TextMessage:
        context_repo = f"{resources}\n\n" if resources else ""
        hints = (
            f"## Hints\n{task.hints_text.strip()}\n\n"
            if task.hints_text.strip()
            else ""
        )
        return cls._msg(
            Role.USER,
            f"# Task: {task.instance_id}\n"
            f"Repository: {task.repo}\n\n"
            f"## Issue\n{task.problem_statement}\n\n"
            f"{hints}"
            f"{context_repo}"
            "Locate the relevant files and fix the issue.",
        )

    @classmethod
    def observation(cls, stdout: str) -> TextMessage:
        return cls._msg(
            Role.USER,
            f"Observation:\n```python\n{stdout}\n```",
        )

    @classmethod
    def crash(cls, stderr: str, stdout: str = "") -> TextMessage:
        content = (
            "Observation: your code raised an error.\n"
            f"stderr:\n```python\n{stderr}\n```\n"
        )
        if stdout:
            content += f"stdout:\n```python\n{stdout}\n```\n"
        content += (
            "Fix it and retry. Reply with exactly one ```python code block, "
            "do not use imports. The block may contain multiple lines and "
            "multiple tool calls; wrap each call in its own print(...)."
        )
        return cls._msg(Role.USER, content)

    @classmethod
    def no_answer(cls) -> TextMessage:
        return cls._msg(
            Role.USER,
            "Observation: your previous response was empty. "
            "Reply with exactly one ```python code block, no imports, and "
            "no text outside it. It may contain multiple lines and multiple "
            "tool calls; wrap each call in its own print(...).",
        )

    @classmethod
    def no_code(cls) -> TextMessage:
        return cls._msg(
            Role.USER,
            "Observation: no ```python code block was found. "
            "Reply with exactly one ```python code block, no imports, and "
            "no text outside it. It may contain multiple lines and multiple "
            "tool calls; wrap each call in its own print(...).",
        )

    @classmethod
    def no_output(cls) -> TextMessage:
        return cls._msg(
            Role.USER,
            "Observation: the code ran without errors but printed nothing. "
            "Reply with exactly one ```python code block and no imports. "
            "It may contain multiple lines and multiple tool calls; wrap "
            "each call in its own print(...) so its result is visible. "
            "Continue, or call the exposed get_patch() tool to retrieve the "
            "patch from Docker and store its result with "
            "print(patch_text := get_patch()), then call "
            "print(final_answer(patch_text)) if the fix is verified. Never "
            "assign to or define a tool name."
        )

    @staticmethod
    def _msg(role: Role, content: str) -> TextMessage:
        return TextMessage(role=role, content=content)
