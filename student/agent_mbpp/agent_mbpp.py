import ast
import logging
import time

from agent_common.agent import Agent
from agent_common.client_protocol import Client
from agent_common.extractor import Extractor
from agent_common.models import (
    MBPPTaskInput,
    SolutionOutput,
    Status,
)
from agent_common.models import Message, Role
from agent_common.errors import LLMClientError, MBPPAgentError
from agent_mbpp.agent_messages import Prompt
from sandbox import Sandbox, ExitStatus, ExecutionResult


logger = logging.getLogger(__name__)


class MBPPAgent(Agent[MBPPTaskInput]):
    def __init__(
        self,
        client: Client,
        extractor: Extractor,
        sandbox: Sandbox,
        output_file: str,
    ) -> None:
        super().__init__(client, extractor, sandbox, output_file)
        self.max_iterations: int = 10
        self.last_code: str = ""
        self.last_error: str = ""
        self.validated_code: str = ""
        self.raw_text: str = ""
        self.clean_code_str: str = ""
        self.exec_result: ExecutionResult | None = None

    def initialize(self, task: MBPPTaskInput) -> None:
        tools_doc = self.sandbox.get_tools_documentation()
        system_content = Prompt.SYSTEM_PROMPT.value.format(tool=tools_doc)
        task_content = Prompt.TASK.value.format(
            definition=task.task_definition,
            signature=task.function_definition,
            test=task.test_list[0],
        )
        self.history = [
            Message(role=Role.SYSTEM, content=system_content),
            Message(role=Role.USER, content=task_content),
        ]

    def thought(self) -> None:
        try:
            llm_answer = self.client.call_llm(self.history)
        except LLMClientError as e:
            logger.error(f"Error LLM client : {e}")
            self.status = Status.LLM_ERROR
            self.last_error = str(e)
            return  # where do we need to catch errors ?

        raw_text = (llm_answer.content or "") if llm_answer else ""
        if not raw_text and llm_answer and llm_answer.reasoning:
            raw_text = llm_answer.reasoning

        if not raw_text:
            logger.info("Empty response from LLM")
            self.set_status(Status.NO_ANSWER)
        else:
            self.raw_text = raw_text

    def extracting(self) -> None:
        if self.status != Status.NEW_LOOP:
            return

        extracted = self.extractor.extract_code(self.raw_text)
        logger.info(f"Extracted code: {extracted}")

        if not extracted:
            logger.info("No valid code extracted")
            self.set_status(Status.NO_CODE)
        else:
            self.clean_code_str = self._clean_code(extracted)

    def acting(self) -> None:
        if self.status != Status.NEW_LOOP:
            return

        self.exec_result = self.sandbox.execute(self.clean_code_str)

        if self.validated_code:
            if not self.sandbox.finished:
                logger.info("final_answer was not called")
                self.set_status(Status.NO_OUTPUT)
            return

        if self.exec_result.status == ExitStatus.CRASH:
            logger.info("Code execution crashed in sandbox")
            self.set_status(Status.CRASH)
            self.last_code = self.clean_code_str
            return

        if not self.sandbox.finished:
            logger.info("All asserts passed; requesting final_answer call")
            self.validated_code = self.clean_code_str
            self.last_code = self.clean_code_str

    def observation(self) -> None:
        assistant_reply = (
            self.raw_text
            if self.status != Status.NO_ANSWER
            else "[Empty response]"
        )
        clean_code_msg = (
            Prompt.CODE_BLOCK.value.format(code=self.clean_code_str)
            if self.clean_code_str else ""
        )

        match self.status:
            case Status.NO_ANSWER:
                retry_prompt = self._format_missing_output(
                    Prompt.NO_ANSWER.value)
                self._update_history(assistant_reply, retry_prompt)

            case Status.NO_CODE:
                no_code_msg = self._format_missing_output(Prompt.NO_CODE.value)
                self._update_history(assistant_reply, no_code_msg)

            case Status.NO_OUTPUT:
                crash_final_msg = Prompt.FINAL_ANSWER_CRASH.value.format(
                    code=self.validated_code)
                self.last_error = crash_final_msg
                self._update_history(clean_code_msg, crash_final_msg)

            case Status.CRASH:
                stdout = self.exec_result.stdout if self.exec_result else ""
                stderr = self.exec_result.stderr if self.exec_result else ""

                error_msg = Prompt.CODE_CRASH.value.format(
                    code=self.clean_code_str,
                    stdout=stdout,
                    stderr=stderr,
                )
                self.last_error = error_msg
                self._update_history(clean_code_msg, error_msg)

            case Status.NEW_LOOP:
                passed_msg = Prompt.ASSERT_PASSED.value.format(
                    code=self.clean_code_str)
                self.last_error = passed_msg
                self._update_history(clean_code_msg, passed_msg)

            case Status.LLM_ERROR:
                pass

    def generate_solution(
            self, success: bool, error: str = "") -> SolutionOutput:
        if self.task is None:
            raise MBPPAgentError("Cannot execute step:"
                                 "no task has been initialized.")
        solution_code = (
            self.sandbox.final_code
            if self.sandbox.finished
            else self.validated_code
        )
        solution = SolutionOutput(
            task_id=str(self.task.task_id),
            benchmark="mbpp",
            success=success,
            solution=solution_code,
            iterations=len(self.client.steps),
            total_requests=self.client.total_requests,
            total_input_tokens=sum(
                step.input_tokens for step in self.client.steps),
            total_output_tokens=sum(
                step.output_tokens for step in self.client.steps),
            total_time_seconds=round(time.time() - self.start_time, 2),
            steps=self.client.steps,
            system_prompt=Prompt.SYSTEM_PROMPT.value,
            error=error or self.last_error or None,
        )
        self.save_solution(solution)
        return solution

    def _format_missing_output(self, prompt_template: str) -> str:
        # we have possibility to simplify with .format
        prev_code = self.validated_code or self.last_code
        if not prev_code:
            return prompt_template.format(context="")

        context = (
            f"Previous Code:\n```python\n{prev_code}\n```\n"
            f"Previous Error:\n{self.last_error or ''}\n"
        )
        return prompt_template.format(context=context)

    def _update_history(
            self, assistant_reply: str, user_feedback: str) -> None:

        del self.history[2:]
        self.history.append(Message(
            role=Role.ASSISTANT, content=assistant_reply))
        self.history.append(Message(role=Role.USER, content=user_feedback))

    @staticmethod
    def _clean_code(code: str) -> str:
        try:
            return ast.unparse(ast.parse(code))
        except SyntaxError:
            return code.strip()
