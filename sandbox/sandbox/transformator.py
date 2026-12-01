import inspect
from dataclasses import dataclass
from typing import Any

from json_schema_to_pydantic import create_model
from mcp.types import Prompt, Tool


@dataclass
class ToolInfo:
    name: str
    func: str
    description: str


@dataclass
class DataMCP:
    client: Any
    prompts: Any
    ressources: Any
    tools: list[Tool]


class Transformator:
    def __init__(self, raw_data: DataMCP):
        self.raw_data = raw_data

    def get_callable_tools(self) -> list[Any]:
        return [tool.model_dump() for tool in self.raw_data.tools]

    def get_callable_prompts(self) -> list[dict]:
        return [prompt.model_dump() for prompt in self.raw_data.prompts]

    async def get_clean_ressources(self) -> str:
        texts = []
        async with self.raw_data.client:
            for ressource in self.raw_data.ressources:
                contents = await self.raw_data.client.read_resource(
                    ressource.uri
                )
                texts.append(
                    f"Ressource URI={ressource.uri},"
                    f" Content={contents[0].text}"
                )
        return "\n\n".join(texts)

    def get_clean_tools(self) -> str:
        clean_tools = ""
        for tool in self.raw_data.tools:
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
        for prompt in self.raw_data.prompts:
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
