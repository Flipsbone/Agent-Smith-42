
import logging
import time

# from collections.abc import Callable
# from functools import wraps
# from typing import Any
from src.agent_mbpp.llm_client import LLMClient
from src.enums import Answer
from src.errors import LLMClientError
from src.extractor.extractor import Extractor
from src.models import (
    MBPPTaskInput,
    Message,
    Role,
    SolutionOutput,
    StepMetrics,
)
from src.sandbox.sandbox import AssertOutput, ExitStatus, Sandbox

logger = logging.getLogger(__name__)


class MBPPAgent:

    def __init__(
            self,
            client: LLMClient,
            extractor: Extractor,
            sandbox: Sandbox,
            output_file: str
            ) -> None:

        self.client: LLMClient = client
        self.extractor: Extractor = extractor
        self.sandbox: Sandbox = sandbox
        self.output_file: str = output_file

        self.start_time: float = 0
        self.max_iteration: int = 10
        self.llm_no_answer = self._create_message(Answer.NoAnswer)
        self.llm_no_code = self._create_message(Answer.NoCode)
        self.llm_code_crash = self._create_message(Answer.CodeCrash)
        self.llm_assert_crash = self._create_message(Answer.AssertCrash)

    # @staticmethod
    # def init_timer(run: Callable[..., Any]) -> Callable[..., Any]:
    #     @wraps(run)
    #     def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
    #         self.start_time = time.time()
    #         return run(self, *args, **kwargs)
    #     return wrapper

    # @init_timer
    def run(self, task: MBPPTaskInput) -> SolutionOutput:
        self.start_time = time.time()

        task_content = f"{task.task_definition}\n{task.function_definition}"
        system = self._create_message(Answer.SystemPrompt.value, Role.SYSTEM)
        user = self._create_message(task_content)
        messages: list[Message] = [system, user]

        for _ in range(self.max_iteration):
            try:
                llm_answer = self.client.call_llm(messages)
            except LLMClientError as e:
                logger.error(f"Error LLM client : {e}")
                return self._generate_solution(
                    task=task,
                    steps=self.client.steps,
                    error=str(e),
                )

            if llm_answer is None or not llm_answer.content:
                messages.append(self.llm_no_answer)
                continue

            code = self.get_code(llm_answer.content)
            if isinstance(code, Message):
                messages.append(code)
                continue

            stdout, stderr, output_status = self.sandbox.execute(code)
            if output_status is ExitStatus.CRASH:
                self.crash_message(messages, stderr, stdout)
                continue

            result_asserts = self.sandbox.run_asserts(task.test_list)
            if self.assert_check(result_asserts, messages) is False:
                continue

            if self.sandbox.finished is False:
                messages.append(self._create_message(Answer.AssertPassed))
                continue

            return self._generate_solution(
                task,
                self.client.steps,
                self.sandbox.final_code,
                success=True
            )

        return self._generate_solution(
            task=task,
            steps=self.client.steps,
            error="Max iterations reached without calling final_answer.",
        )

    @staticmethod
    def _create_message(
        answer: Answer | str,
        role: Role = Role.USER
    ) -> Message:
        if isinstance(answer, Answer):
            return Message(role=role, content=answer.value)
        return Message(role=role, content=answer)

    def assert_check(
            self,
            result_asserts: list[AssertOutput],
            messages: list[Message]
    ) -> bool:
        count_valid = 0
        for asserts in result_asserts:
            if asserts.status != ExitStatus.VALID:
                self.assert_message(
                    messages,
                    asserts.code_check,
                    asserts.stderr
                )
            else:
                count_valid += 1
        return count_valid == len(result_asserts)

    def handle_api_response(self,  messages: list[Message]) -> Message | None:
        try:
            api_response = self.client.call_llm(messages)
        except LLMClientError as e:
            raise LLMClientError(f"LLM execution failed: {e}")
        return api_response

    def get_code(self, answer: str) -> str | Message:
        code = self.extractor.extract_code(answer)
        if code is None:
            return self.llm_no_code
        return code

    def crash_message(
            self,
            messages: list[Message],
            stderr: str,
            stdout: str
    ) -> None:
        temp_mess = self.llm_code_crash.model_copy()
        if temp_mess.content is not None:
            temp_mess.content += stderr
            temp_mess.content += f"""
Here is the stdout:
{stdout}
"""
        messages.append(temp_mess)

    def assert_message(
            self,
            messages: list[Message],
            code_check: str,
            stderr: str
    ) -> None:
        output_txt = f"""\n
The code you runned:
{code_check}
Here is the traceback:
{stderr}
"""
        temp_mess = self.llm_assert_crash.model_copy()
        if temp_mess.content is not None:
            temp_mess.content += output_txt
        messages.append(temp_mess)

    def _generate_solution(
        self,
        task: MBPPTaskInput,
        steps: list[StepMetrics],
        solution: str = "",
        error: str = "",
        success: bool = False,
    ) -> SolutionOutput:
        return SolutionOutput(
            task_id=str(task.task_id),
            benchmark="mbpp",
            success=success,
            solution=solution,
            iterations=len(steps),
            total_requests=self.client.total_requests,
            total_input_tokens=sum(s.input_tokens for s in steps),
            total_output_tokens=sum(s.output_tokens for s in steps),
            total_time_seconds=round(time.time() - self.start_time, 2),
            steps=steps,
            system_prompt=Answer.SystemPrompt.value,
            error=error or None
        )

    @staticmethod
    def save_solution(
            solution: SolutionOutput,
            filepath: str = "solution.json"
            ) -> None:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(solution.model_dump_json(indent=4))
        # maybe to add each solution in a bigger class
        # that adds all the solution in a list and write
        # them all at once
