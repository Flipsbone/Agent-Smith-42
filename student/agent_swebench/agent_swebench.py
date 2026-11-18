
import logging
import time

from agent_common import (
    Agent,
    Extractor,
    Message,
    Status,
    SWEBenchTaskInput,
)

from agent_swebench.llm_client import LLMClient
from agent_swebench.writer import Writer
from sandbox import Sandbox

logger = logging.getLogger(__name__)


class SWEBenchAgent(Agent[SWEBenchTaskInput]):
    max_iterations = 30
    benchmark = "swebench"
    code: str = ""
    solution: str = ""
    status: Status = Status.NEW_LOOP

    def __init__(
        self,
        client: LLMClient,
        extractor: Extractor,
        sandbox: Sandbox,
        output_file: str,
    ) -> None:
        super().__init__(client, extractor, sandbox, output_file)
        self.history: list[Message] = []

    @property
    def task_id(self) -> str:
        return self.task.instance_id

    def get_system_prompt(self) -> str:
        return Writer.system(self.sandbox.get_tools_documentation()).content

    def initialize(self, task: SWEBenchTaskInput) -> None:
        self.history = [
            Writer.system(self.sandbox.get_tools_documentation()),
            Writer.task(task),
        ]
        self.task: SWEBenchTaskInput = task
        self.start_time: float = time.time()
        self.index = 0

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
        # self.answer = self.client.call_llm(self.history)

        # if not self.answer or not self.answer.content:
        #     self.set_status(Status.NO_ANSWER)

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
        # if self.status is Status.NO_ANSWER or not self.answer.content:
        #     return

        # self.code = self.extractor.extract_code(self.answer.content)

        # if not self.code:
        #     self.set_status(Status.NO_CODE)

    def acting(self) -> None:
        if self.status in {Status.NO_ANSWER, Status.NO_CODE}:
            return

        exec_result = self.sandbox.execute(self.code)

        self.stdout, self.stderr = exec_result.stdout, exec_result.stderr
        self.solution = exec_result.solution

        if self.solution:
            self.set_status(Status.FINISHED)

        elif not self.stdout and not self.stderr:
            self.set_status(Status.NO_OUTPUT)

        elif self.stderr:
            self.set_status(Status.CRASH)

        elif self.stdout and not self.stderr:
            self.set_status(Status.OUTPUT)

    def observation(self) -> None:
        self.index += 1

        match self.status:
            case Status.NO_ANSWER:
                self.history.append(Writer.no_answer())

            case Status.NO_CODE:
                self.history.append(Writer.no_code())

            case Status.NO_OUTPUT:
                self.history.append(Writer.no_output())

            case Status.CRASH:
                self.history.append(Writer.crash(self.stderr, self.stdout))

            case Status.OUTPUT:
                self.history.append(Writer.observation(self.stdout))

            case Status.FINISHED:
                self.index = self.max_iterations
