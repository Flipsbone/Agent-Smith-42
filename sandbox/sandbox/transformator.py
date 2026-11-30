import inspect
from dataclasses import dataclass

from json_schema_to_pydantic import create_model
from mcp.types import Tool, Prompt


@dataclass
class ToolInfo:
    name: str
    func: str
    description: str


class Transformator:
    def __init__(self, tools: list[Tool], prompts: list[Prompt] = []):
        self.tools = tools
        self.prompts: list[Prompt] = prompts

    def get_clean_tools(self) -> str:
        clean_tools = ""
        for tool in self.tools:
            Model = create_model(tool.input_schema)
            name = tool.name
            desc = tool.description
            if desc is None:
                desc = "Add the tool docstring in mcp server" \
                        "to have a description"
            sign = f"def {name}{inspect.signature(Model)}:"
            sign = sign.replace(" None:", " str:")
            clean_tools += f"Function: {name}\n{sign}\n{desc}\n\n"
        return clean_tools

    def _format_prompt_params(self, prompt: Prompt) -> str:
        params: list[str] = []
        if prompt.arguments is not None:
            for arg in prompt.arguments:
                if arg.required:
                    params.append(f"{arg.name}: str")
                else:
                    params.append(f"{arg.name}: str | None = None")
        return ", ".join(params)

    def get_clean_prompts(self) -> str:
        clean_prompts = ""
        for prompt in self.prompts:
            desc = prompt.description
            if desc is None:
                desc = (
                    "Add the prompt docstring in mcp server "
                    "to have a description"
                )
            params = self._format_prompt_params(prompt)
            sign = f"def {prompt.name}({params}) -> str:"
            clean_prompts += f"Prompt: {prompt.name}\n{sign}\n{desc}\n\n"
        return clean_prompts
