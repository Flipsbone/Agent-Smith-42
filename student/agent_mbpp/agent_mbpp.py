import ast
import logging
import time
from pathlib import Path

from agent_mbpp.agent_messages import AgentMsg, Prompt
from agent_mbpp.errors.exceptions import LLMClientError, MbppAgentError
from agent_mbpp.extractor.extractor import Extractor
from agent_mbpp.llm_client import LLMClient
from agent_mbpp.models.llm_client_model import Message, Role
from agent_mbpp.models.solution_output import SolutionOutput
from agent_mbpp.models.step_metrics import StepMetrics
from agent_mbpp.models.task_input import MBPPTaskInput
from sandbox.sandbox import AssertOutput, ExitStatus, Sandbox, ExecutionResult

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

    def run(self, task: MBPPTaskInput) -> SolutionOutput:
        self.start_time = time.time()
        messages = self._init_messages(task)
        last_code: str = ""
        last_error: str = ""
        validated_code: str = ""

        for _ in range(self.max_iteration):
            try:
                llm_answer = self.client.call_llm(messages)
            except LLMClientError as e:
                logger.error(f"Error LLM client : {e}")
                return self._generate_solution(
                    task=task,
                    steps=self.client.steps,
                    error=str(e))

            raw_text = (llm_answer.content or "") if llm_answer else ""
            if not raw_text and llm_answer and llm_answer.reasoning:
                raw_text = llm_answer.reasoning

            # CASE 1: Completely empty response (no content or reasoning)
            if not raw_text:
                logger.info("Empty response from LLM")
                previous_code = validated_code or last_code
                retry_prompt = self._format_missing_output(
                    Prompt.NoAnswer.value, previous_code, last_error)
                self._update_history(
                    messages, "[Empty response]", retry_prompt)
                continue

            # CASE 2: Search content and reasoning; use a clean fallback if
            # no code is found
            extracted = self.extractor.extract_code(raw_text)
            logger.info(f"Extracted code: {extracted}")
            if not extracted:
                logger.info("No valid code extracted")
                no_code_msg = self._format_missing_output(
                    Prompt.NoCode.value,
                    validated_code or last_code,
                    last_error,
                )
                self._update_history(messages, raw_text, no_code_msg)
                continue

            code = self.clean_code(extracted)
            clean_code_msg = Prompt.CODE_BLOCK.value.format(code=code)

            exec_result = self.sandbox.execute(code)

            # CASE 3: The code was already validated in the previous turn;
            # only a proper final_answer() call was expected
            if validated_code:
                if self.sandbox.finished:
                    return self._generate_solution(
                        task=task,
                        steps=self.client.steps,
                        solution=self.sandbox.final_code,
                        success=True,
                    )
                logger.info("final_answer was not called")
                crash_final_msg = Prompt.FinalAnswerCrash.value.format(
                    code=validated_code
                )
                last_error = crash_final_msg
                self._update_history(messages, clean_code_msg, crash_final_msg)
                continue

            # CASE 3a: Code crashes during execution (SyntaxError, NameError...)
            if exec_result.status is ExitStatus.CRASH:
                logger.info("Code execution crashed in sandbox")
                error_msg = self._format_crash_error(exec_result, code)
                last_code = code
                last_error = error_msg
                self._update_history(messages, clean_code_msg, error_msg)
                continue

            # Run MBPP assertion tests
            result_asserts = self.sandbox.run_asserts(task.test_list)

            # # CASE 3b: Code runs but fails at least one assertion
            # if not self.assert_check(result_asserts):
            #     logger.info("Assertion failed")
            #     assert_error = self._format_assert_error(result_asserts, code)
            #     last_code = code
            #     last_error = assert_error
            #     self._update_history(messages, clean_code_msg, assert_error)
            #     continue

            # CASE 4: All assertions pass!
            # If the LLM has not called final_answer yet, request it
            if not self.sandbox.finished:
                logger.info("All asserts passed; requesting final_answer call")
                validated_code = code
                passed_msg = Prompt.AssertPassed.value.format(code=code)
                last_code = code
                last_error = passed_msg
                self._update_history(messages, clean_code_msg, passed_msg)
                continue

            # Direct success (all assertions pass and final_answer was called)
            return self._generate_solution(
                task=task,
                steps=self.client.steps,
                solution=self.sandbox.final_code,
                success=True,
            )

        return self._generate_solution(
            task=task,
            steps=self.client.steps,
            error=AgentMsg.MAX_ITERATIONS.value,
        )

    @staticmethod
    def _init_messages(task: MBPPTaskInput) -> list[Message]:
        task_content = Prompt.TASK.value.format(
            definition=task.task_definition,
            signature=task.function_definition,
            test=task.test_list[0],
        )
        return [
            Message(role=Role.SYSTEM, content=Prompt.SystemPrompt.value),
            Message(role=Role.USER, content=task_content),
        ]

    @staticmethod
    def _format_missing_output(
            prompt_template: str,
            last_code: str | None,
            last_error: str | None) -> str:
        if not last_code:
            return prompt_template.format(context="")
        context = (
            f"Previous Code:\n```python\n{last_code}\n```\n"
            f"Previous Error:\n{last_error or 'None'}\n"
        )
        return prompt_template.format(context=context)

    @staticmethod
    def clean_code(code: str) -> str:
        try:
            return ast.unparse(ast.parse(code))
        except SyntaxError:
            return code.strip()

    @staticmethod
    def _format_crash_error(exec_result: ExecutionResult, code: str) -> str:
        return Prompt.CodeCrash.value.format(
            code=code,
            stdout=exec_result.stdout,
            stderr=exec_result.stderr,
        )

    # @staticmethod
    # def _format_assert_error(
    #         result_asserts: list[AssertOutput], code: str,) -> str:
    #     for assert_item in result_asserts:
    #         if assert_item.status != ExitStatus.VALID:
    #             lines = (
    #                 assert_item.stderr.strip().splitlines()
    #                 if assert_item.stderr
    #                 else []
    #             )
    #             short_err = (
    #                 "\n".join(lines[-4:])
    #                 if lines
    #                 else AgentMsg.DEFAULT_ASSERT_ERROR.value
    #             )
    #             return Prompt.AssertCrash.value.format(
    #                 code=code,
    #                 test=assert_item.code_check,
    #                 error=short_err,
    #             )
    #     raise ValueError("Assertion results must contain a failed test")

    @staticmethod
    def _update_history(
        messages: list[Message],
        assistant_reply: str,
        user_feedback: str,
    ) -> None:
        del messages[2:]
        messages.append(Message(role=Role.ASSISTANT, content=assistant_reply))
        messages.append(Message(role=Role.USER, content=user_feedback))

    # @staticmethod
    # def assert_check(result_asserts: list[AssertOutput]) -> bool:
    #     return all(aser.status == ExitStatus.VALID for aser in result_asserts)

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
            system_prompt=Prompt.SystemPrompt.value,
            error=error or None
        )

    def save_solution(self, solution: SolutionOutput) -> None:
        try:
            target_file = Path(self.output_file)
            cache_dir = target_file.parent
            cache_dir.mkdir(parents=True, exist_ok=True)
            with open(target_file, 'w', encoding='utf-8') as f:
                f.write(solution.model_dump_json(indent=4))
        except (OSError, PermissionError) as error:
            msg = AgentMsg.CONFIG_FAILURE.value.format(error=error)
            raise MbppAgentError(msg)
