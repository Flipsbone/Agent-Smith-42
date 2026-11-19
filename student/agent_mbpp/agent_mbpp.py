import logging
import time

from agent_common import (
    Agent,
    Client,
    Extractor,
    MBPPTaskInput,
    Status,
)

from agent_mbpp.writer import Writer
from sandbox import Sandbox

logger = logging.getLogger(__name__)


class MBPPAgent(Agent[MBPPTaskInput]):
    max_iterations = 10
    benchmark = "mbpp"

    def __init__(
        self,
        client: Client,
        extractor: Extractor,
        sandbox: Sandbox,
        output_file: str,
    ) -> None:
        super().__init__(client, extractor, sandbox, output_file)
        self.stderr: str = ""
        self.validated_code: str = ""
        self.last_code: str = ""
        self.raw_text: str = ""
        self.code: str = ""
        self.index: int = 0
        self.status: Status = Status.NEW_LOOP

    @property
    def task_id(self) -> str:
        return str(self.task.task_id)

    def _previous_attempt_context(self) -> str:
        prev_code = self.validated_code or self.last_code
        if not prev_code:
            return ""

        return (
            f"Previous Code:\n{Writer.code_block(prev_code)}\n"
            f"Previous Error:\n{self.stderr}\n"
        )

    def get_system_prompt(self) -> str:
        return Writer.system(self.sandbox.clean_tools).content

    def initialize(self, task: MBPPTaskInput) -> None:
        self.history = [
            Writer.system(self.sandbox.clean_tools),
            Writer.task(task),
        ]
        self.task = task
        self.start_time = time.perf_counter()

    def thought(self) -> None:
        self.raw_text = ""

        llm_answer = self.client.call_llm(self.history)
        if llm_answer is None:
            logger.info("No valid response from LLM.")
            self.set_status(Status.NO_ANSWER)
            return

        raw_text = llm_answer.content or ""
        if not raw_text and llm_answer.reasoning:
            logger.warning("Empty content, falling back on reasoning.")
            raw_text = llm_answer.reasoning

        if not raw_text:
            logger.info("Empty response from LLM.")
            self.set_status(Status.NO_ANSWER)
            return

        self.raw_text = raw_text

    def extracting(self) -> None:
        if self.status != Status.NEW_LOOP:
            return

        raw_extracted_code = self.extractor.extract_code(self.raw_text)
        logger.info(f"Extracted code: {raw_extracted_code}")

        if not raw_extracted_code:
            logger.info("No valid code extracted.")
            self.set_status(Status.NO_CODE)
        else:
            self.code = self.extractor.clean_code(raw_extracted_code)

    def acting(self) -> None:
        if self.status != Status.NEW_LOOP:
            return

        self.exec_result = self.sandbox.execute(self.code)

        if self.sandbox.finished:
            logger.info("final_answer called, stopping loop")
            self.set_status(Status.FINISHED)
            return

        if self.validated_code:
            if not self.sandbox.finished:
                logger.info("final_answer was not called")
                self.set_status(Status.NO_OUTPUT)
            return

        if self.exec_result.stderr:
            logger.info("Code execution crashed in sandbox")
            self.set_status(Status.CRASH)
            self.last_code = self.code
            return

        logger.info("All asserts passed; requesting final_answer call")
        self.validated_code = self.code
        self.last_code = self.code

    def observation(self) -> None:
        assistant_reply = (
            self.raw_text
            if self.status != Status.NO_ANSWER
            else "[Empty response]"
        )
        clean_code_msg = Writer.code_block(self.code) if self.code else ""

        match self.status:
            case Status.NO_ANSWER:
                self._update_history(assistant_reply, Writer.no_answer())

            case Status.NO_CODE:
                msg = Writer.no_code(self._previous_attempt_context())
                self._update_history(assistant_reply, msg)

            case Status.NO_OUTPUT:
                msg = Writer.final_answer_crash(self.validated_code)
                self.stderr = msg.content
                self._update_history(clean_code_msg, msg)

            case Status.CRASH:
                stdout = self.exec_result.stdout if self.exec_result else ""
                stderr = self.exec_result.stderr if self.exec_result else ""

                msg = Writer.code_crash(
                    code=self.code, stderr=stderr, stdout=stdout
                )
                self.stderr = msg.content
                self._update_history(clean_code_msg, msg)

            case Status.NEW_LOOP:
                msg = Writer.assert_passed(self.code)
                self.stderr = msg.content
                self._update_history(clean_code_msg, msg)

            case Status.LLM_ERROR:
                pass

            case Status.FINISHED:
                pass
