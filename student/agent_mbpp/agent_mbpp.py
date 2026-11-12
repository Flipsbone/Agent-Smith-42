import logging
import time
from pathlib import Path

from agent_mbpp.agent_messages import Answer
from agent_mbpp.errors.exceptions import LLMClientError, MbppAgentError
from agent_mbpp.extractor.extractor import Extractor
from agent_mbpp.llm_client import LLMClient
from agent_mbpp.models.llm_client_model import Message, Role
from agent_mbpp.models.solution_output import SolutionOutput
from agent_mbpp.models.step_metrics import StepMetrics
from agent_mbpp.models.task_input import MBPPTaskInput
from sandbox import Sandbox  # type:ignore
from sandbox.models.execution_types import ExitStatus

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

    def _add_tools_prompt(self) -> str:
        tools_doc = self.sandbox.get_tools_documentation()
        return f"{Answer.SystemPrompt.value}\nAvailable tools:\n{tools_doc}\n"

    def run(self, task: MBPPTaskInput) -> SolutionOutput:
        self.start_time = time.time()
        self.sandbox.restrict_env["test_list"] = task.test_list
        task_content = (
            f"task_definition = {task.task_definition}\n"
            f"function_definition = {task.function_definition}\n"
            f"test_imports = {task.test_imports}\n"
            f"test_list = {task.test_list}"
        )
        system = self._create_message(self._add_tools_prompt(), Role.SYSTEM)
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

            code = self.extractor.extract_code(llm_answer.content)
            if not code:
                messages.append(self.llm_no_code)
                continue

            exec_result = self.sandbox.execute(code)
            if exec_result.status is ExitStatus.CRASH:
                self.crash_message(
                    messages, exec_result.stderr, exec_result.stdout)
                continue

            # result_asserts = self.sandbox.run_asserts(task.test_list)
            # if self.assert_check(result_asserts, messages) is False:
            #     continue

            if self.sandbox.finished is False:
                if exec_result.stdout:
                    messages.append(self._create_message(
                        f"Observation:\n{exec_result.stdout}"))
                else:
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

    # def assert_check(
    #         self,
    #         result_asserts: list[AssertOutput],
    #         messages: list[Message]
    # ) -> bool:
    #     count_valid = 0
    #     for asserts in result_asserts:
    #         if asserts.status != ExitStatus.VALID:
    #             self.assert_message(
    #                 messages,
    #                 asserts.code_check,
    #                 asserts.stderr
    #             )
    #         else:
    #             count_valid += 1
    #     return count_valid == len(result_asserts)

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

#     def assert_message(
#             self,
#             messages: list[Message],
#             code_check: str,
#             stderr: str
#     ) -> None:
#         output_txt = f"""\n
# The code you runned:
# {code_check}
# Here is the traceback:
# {stderr}
# """
#         temp_mess = self.llm_assert_crash.model_copy()
#         if temp_mess.content is not None:
#             temp_mess.content += output_txt
#         messages.append(temp_mess)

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

    def save_solution(
            self,
            solution: SolutionOutput
            ) -> None:
        try:
            target_file = Path(self.output_file)
            cache_dir = target_file.parent
            cache_dir.mkdir(parents=True, exist_ok=True)
            with open(target_file, 'w', encoding='utf-8') as f:
                f.write(solution.model_dump_json(indent=4))
        except (OSError, PermissionError) as error:
            raise MbppAgentError(f"Configuration failure: {error}")
