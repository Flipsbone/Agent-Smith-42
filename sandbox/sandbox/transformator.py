from dataclasses import dataclass
from typing import Any


@dataclass
class ToolInfo:
    name: str
    func: str
    description: str


class Transformator:
    def __init__(self, tools: list[Any]):
        self.tools: list[dict[str, Any]] = [
            tool.model_dump() for tool in tools]

    def get_clean_tools(self) -> list[ToolInfo]:
        clean_tools = []
        for each_tool in self.tools:
            func = self.format_tool_signature(each_tool)
            name = each_tool["name"]
            desc = each_tool["description"]
            clean_tools.append(
                ToolInfo(
                    name,
                    func,
                    desc
                )
            )
        return clean_tools

    @staticmethod
    def format_tool_signature(tool: dict[str, Any]) -> str:
        name = tool.get("name", "unknown_func")
        desc = tool.get("description", "")
        props = tool.get("input_schema", {}).get("properties", {})

        type_map = {
            "string": "str",
            "integer": "int",
            "number": "float",
            "boolean": "bool"
            }

        params = []
        for key, val in props.items():
            json_type = val.get("type", "Any")
            if json_type == "array":
                item_type = val.get("items", {}).get("type", "Any")
                py_type = f"list[{type_map.get(item_type, 'Any')}]"
            else:
                py_type = type_map.get(json_type, "Any")
            params.append(f"{key}: {py_type}")

        param_str = ", ".join(params)

        out_props = tool.get("output_schema", {}).get("properties", {})
        out_type = out_props.get("result", {}).get("type", "Any")
        py_out = type_map.get(out_type, "Any")

        return f'def {name}({param_str}) -> {py_out}:\n    """{desc}"""'
