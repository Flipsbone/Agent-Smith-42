import logging

from agent_common import (
    Agent,
    AgentConfig,
    Extractor,
    LLMClient,
    MBPPConfig,
    MBPPTaskInput,
    Status,
)

from agent_mbpp.writer import Writer
from sandbox import Sandbox

logger = logging.getLogger(__name__)


class MBPPAgent(Agent[MBPPTaskInput]):
    benchmark = "mbpp"
    config_model: type[AgentConfig] = MBPPConfig

    def __init__(
            self,
            client: LLMClient,
            extractor: Extractor,
            sandbox: Sandbox,
            output_file: str,
            config: AgentConfig) -> None:

        super().__init__(client, extractor, sandbox, output_file, config)
        self.stderr: str = ""
        self.validated_code: str = ""
        self.last_code: str = ""
        self.raw_text: str = ""
        self.code: str = ""
        self.status: Status = Status.NEUTRAL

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
        if self.status != Status.NEUTRAL:
            return

        raw_extracted_code = self.extractor.extract_code(self.raw_text)
        logger.info("\n\n=================================\n\n\n")
        logger.info(f"Extracted code:\n {raw_extracted_code}")
        logger.info("\n\n=================================\n\n\n")

        if not raw_extracted_code:
            logger.info("No valid code extracted.")
            self.set_status(Status.NO_CODE)
        else:
            self.code = self.extractor.clean_code(raw_extracted_code)

    def acting(self) -> None:
        if self.status != Status.NEUTRAL:
            return

        self.exec_result = self.sandbox.execute(self.code)
        self._record_sandbox_step(
            self.code, self.exec_result.stdout, self.exec_result.stderr
        )
        logger.info(
            f"Sandbox stdout: {self.exec_result.stdout!r} | "
            f"stderr: {self.exec_result.stderr!r}"
        )

# this line to change
        if self.sandbox.solution:
            logger.info("final_answer called, stopping loop")
            self.solution = self.sandbox.solution
            self.set_status(Status.FINISHED)
            return

        if self.validated_code:
            logger.info("final_answer was not called")
            self.set_status(Status.NO_OUTPUT)
            return

        # to add if error in stdout
        if self.exec_result.stderr:
            logger.info("Code execution crashed in sandbox")
            self.set_status(Status.CRASH)
            self.last_code = self.code
            return

        logger.info("All asserts passed; requesting final_answer call")
        self.validated_code = self.code
        self.last_code = self.code

    def observation(self) -> None:
        if self.status == Status.FINISHED:
            return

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
                stderr = self.exec_result.stderr if self.exec_result else ""
                msg = Writer.final_answer_crash(stderr)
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

            case Status.NEUTRAL:
                msg = Writer.assert_passed()
                self._update_history(clean_code_msg, msg)
