import logging
import time
from pathlib import Path

from agent_common import (
    Extractor,
    SolutionOutput,
    SWEBenchAgentError,
    SWEBenchTaskInput,
)

from agent_swebench.llm_client import LLMClient
from agent_swebench.llm_client_model import Message
from agent_swebench.prompts import (
    NO_ANSWER,
    NO_CODE,
    NO_OUTPUT,
    crash_message,
    observation_message,
    system_message,
    task_message,
)
from agent_swebench.status import Status
from sandbox import ExitStatus, Sandbox

logger = logging.getLogger(__name__)


class SWEBenchAgent:
    def __init__(
        self,
        client: LLMClient,
        extractor: Extractor,
        sandbox: Sandbox,
        output_file: str,
        max_iteration: int = 30,
    ) -> None:

        self.client: LLMClient = client
        self.extractor: Extractor = extractor
        self.sandbox: Sandbox = sandbox
        self.output_file: str = output_file
        self.max_iteration: int = max_iteration

    def _init_loop(self, task: SWEBenchTaskInput) -> None:
        system_msg = system_message(self.sandbox.get_tools_documentation())
        task_msg = task_message(task)
        self.history: list[Message] = [system_msg, task_msg]
        from pprint import pprint
        
        pprint([m.model_dump() for m in self.history], width=100, sort_dicts=False)
        self.task: SWEBenchTaskInput = task
        self.extracted: str = ""
        self.solution: str = ""
        self.status: Status = Status.NEW_LOOP
        self.start_time: float = time.time()

    def _save_solution(self, solution: SolutionOutput) -> None:
        try:
            target_file = Path(self.output_file)
            cache_dir = target_file.parent
            cache_dir.mkdir(parents=True, exist_ok=True)

            with open(target_file, "w", encoding="utf-8") as f:
                f.write(solution.model_dump_json(indent=4))

        except (OSError, PermissionError) as error:
            raise SWEBenchAgentError(f"Configuration failure: {error}")

    def generate_solution(self, success: bool, error: str = "") -> None:
        steps = self.client.steps

        self._save_solution(
            SolutionOutput(
                task_id=str(self.task.instance_id),
                benchmark="swebench",
                success=success,
                solution=self.solution,
                iterations=len(steps),
                total_requests=self.client.total_requests,
                total_input_tokens=sum(step.input_tokens for step in steps),
                total_output_tokens=sum(step.output_tokens for step in steps),
                total_time_seconds=round(time.time() - self.start_time, 2),
                steps=self.client.steps,
                system_prompt=str(self.history[0].content),
                error=error or None,
            )
        )

    def set_status(self, status: Status) -> None:
        if self.status is Status.NEW_LOOP:
            self.status = status

    def _execute_code(self) -> None:
        execution_result = self.sandbox.execute(self.extracted)

        self.stdout = execution_result.stdout
        self.stderr = execution_result.stderr

        # we need to find a compromise on this part, this 'if/else' may be removed
        if (
            self.status is Status.NEW_LOOP
            and not self.stdout
            and not self.stderr
        ):
            self.set_status(Status.NO_OUTPUT)

        else:
            match execution_result.status:
                case ExitStatus.VALID:
                    self.set_status(Status.OUTPUT)
                case ExitStatus.CRASH:
                    self.set_status(Status.CRASH)
                case ExitStatus.FINISHED:
                    self.set_status(Status.FINISHED)

    def observation(self) -> None:
        match self.status:
            case Status.NO_ANSWER:
                self.history.append(NO_ANSWER)
            case Status.NO_CODE:
                self.history.append(NO_CODE)
            case Status.NO_OUTPUT:
                self.history.append(NO_OUTPUT)
            case Status.CRASH:
                self.history.append(crash_message(self.stderr, self.stdout))
            case Status.OUTPUT:
                self.history.append(observation_message(self.stdout))
        self.set_status(Status.NEW_LOOP)

    def code(self) -> None:
        if self.status is Status.NO_ANSWER or not self.answer.content:
            return

        self.extracted = self.extractor.extract_code(self.answer.content)

        if not self.extracted:
            self.set_status(Status.NO_CODE)
        else:
            self._execute_code()

    def thought(self) -> None:

        self.answer = self.client.call_llm(self.history)

        if not self.answer or not self.answer.content:
            self.set_status(Status.NO_ANSWER)

    def run(self, task: SWEBenchTaskInput) -> None:
        self._init_loop(task)

        for _ in range(self.max_iteration):
            self.thought()

            self.code()

            self.observation()

            if self.sandbox.finished:
                self.generate_solution(True)

        self.generate_solution(
            error="Max iterations reached without calling final_answer.",
            success=False,
        )
