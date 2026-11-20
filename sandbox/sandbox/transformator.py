import inspect
from dataclasses import dataclass

from json_schema_to_pydantic import create_model
from mcp.types import Tool


@dataclass
class ToolInfo:
    name: str
    func: str
    description: str


class Transformator:
    def __init__(self, tools: list[Tool]):
        self.tools = tools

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
