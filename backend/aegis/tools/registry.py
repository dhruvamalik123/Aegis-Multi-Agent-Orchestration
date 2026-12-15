import copy
import re
from dataclasses import dataclass
from typing import Any, Callable


ToolHandler = Callable[..., Any]


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    parameters: dict[str, Any]
    handler: ToolHandler

    def to_api_tool(self) -> dict[str, Any]:
        """Convert this definition into the OpenAI-compatible tool format."""

        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": copy.deepcopy(self.parameters),
            },
        }


class ToolRegistry:
    """
    Stores available tools and exposes their definitions to the model.
    """

    def __init__(self):
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]{0,63}", tool.name):
            raise ValueError(f"Invalid tool name: {tool.name}")

        if tool.name in self._tools:
            raise ValueError(f"Tool already registered: {tool.name}")

        if not callable(tool.handler):
            raise ValueError("Tool handler must be callable.")

        if not isinstance(tool.parameters, dict):
            raise ValueError("Tool parameters must be an object schema.")

        if tool.parameters.get("type") != "object":
            raise ValueError("Tool parameters must have type 'object'.")

        if not isinstance(tool.parameters.get("properties", {}), dict):
            raise ValueError("Tool properties must be an object.")

        self._tools[tool.name] = tool

    def get(self, name: str) -> ToolDefinition | None:
        return self._tools.get(name)

    def get_api_tools(self) -> list[dict[str, Any]]:
        """Return all registered tools in the model API format."""

        return [
            tool.to_api_tool()
            for tool in self._tools.values()
        ]