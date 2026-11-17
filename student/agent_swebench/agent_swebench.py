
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
from sandbox import ExitStatus, Sandbox

logger = logging.getLogger(__name__)


class SWEBenchAgent(Agent):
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

    def get_system_prompt(self) -> str:
        return Writer.system(self.sandbox.get_tools_documentation())

    def initialize(self, task: SWEBenchTaskInput) -> None:
        system_msg = Writer.system(
            self.sandbox.get_tools_documentation()
        )
        task_msg = Writer.task(task)

        self.history: list[Message] = [system_msg, task_msg]
        self.task: SWEBenchTaskInput = task
        self.start_time: float = time.time()

    def thought(self) -> None:
        self.answer = self.client.call_llm(self.history)

        if not self.answer or not self.answer.content:
            self.set_status(Status.NO_ANSWER)

    def extracting(self) -> None:
        if self.status is Status.NO_ANSWER or not self.answer.content:
            return

        self.code = self.extractor.extract_code(self.answer.content)

        if not self.code:
            self.set_status(Status.NO_CODE)

    def acting(self) -> None:
        if self.status in {Status.NO_ANSWER, Status.NO_CODE}:
            return

        exec_result = self.sandbox.execute(self.code)
        self.stdout, self.stderr = exec_result.stdout, exec_result.stderr

        if not self.stdout and not self.stderr:
            return self.set_status(Status.NO_OUTPUT)

        match exec_result.status:
            case ExitStatus.VALID:
                self.set_status(Status.OUTPUT)
            case ExitStatus.CRASH:
                self.set_status(Status.CRASH)
            case ExitStatus.FINISHED:
                self.set_status(Status.FINISHED)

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
                self.solution = self.sandbox.solution
                self.index = self.max_iterations
