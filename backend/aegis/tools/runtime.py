import json
import math
from dataclasses import dataclass
from typing import Any

from aegis.tools.registry import ToolRegistry


class ToolRuntimeError(ValueError):
    """Raised when a tool call cannot be processed safely."""


@dataclass(frozen=True)
class ToolExecutionResult:
    tool_call_id: str
    tool_name: str
    content: str
    success: bool

    def to_message(self) -> dict[str, str]:
        """
        Convert the execution result into a Chat Completions
        tool message, preserving the original tool-call ID.
        """

        return {
            "role": "tool",
            "tool_call_id": self.tool_call_id,
            "content": self.content,
        }


class ToolRuntime:
    """
    Validates and executes model-proposed tool calls.

    The model can request a tool, but only this runtime can execute it.
    """

    def __init__(self, registry: ToolRegistry):
        self.registry = registry

    @staticmethod
    def _reject_json_constant(value: str):
        raise ValueError(f"Invalid JSON numeric constant: {value}")

    @staticmethod
    def _serialize_result(
        success: bool,
        result: Any = None,
        error: str | None = None,
    ) -> str:

        payload = {"ok": success}

        if success:
            payload["result"] = result
        else:
            payload["error"] = error or "Tool execution failed."

        return json.dumps(
            payload,
            ensure_ascii=False,
            allow_nan=False,
        )

    def _failure(
        self,
        tool_call_id: str,
        tool_name: str,
        message: str,
    ) -> ToolExecutionResult:

        return ToolExecutionResult(
            tool_call_id=tool_call_id,
            tool_name=tool_name,
            content=self._serialize_result(
                success=False,
                error=message,
            ),
            success=False,
        )

    @staticmethod
    def _validate_arguments(
        schema: dict[str, Any],
        arguments: dict[str, Any],
    ) -> None:
        """Validate the supported subset of JSON Schema."""

        properties = schema.get("properties", {})
        required = schema.get("required", [])
        additional_properties = schema.get("additionalProperties", True)

        if not isinstance(required, list):
            raise ToolRuntimeError("Invalid tool schema: required must be a list.")

        for name in required:
            if name not in arguments:
                raise ToolRuntimeError(
                    f"Missing required argument: {name}"
                )

        for name, value in arguments.items():

            property_schema = properties.get(name)

            if property_schema is None:
                if additional_properties is False:
                    raise ToolRuntimeError(
                        f"Unexpected argument: {name}"
                    )
                continue

            expected_type = property_schema.get("type")

            if expected_type == "string":
                valid = isinstance(value, str)

            elif expected_type == "integer":
                valid = type(value) is int

            elif expected_type == "number":
                valid = (
                    type(value) in (int, float)
                    and (
                        type(value) is int
                        or math.isfinite(value)
                    )
                )

            elif expected_type == "boolean":
                valid = type(value) is bool

            elif expected_type == "object":
                valid = isinstance(value, dict)

            elif expected_type == "array":
                valid = isinstance(value, list)

            else:
                raise ToolRuntimeError(
                    f"Unsupported schema type for argument: {name}"
                )

            if not valid:
                raise ToolRuntimeError(
                    f"Argument '{name}' must be of type {expected_type}."
                )

            if expected_type == "string":
                minimum = property_schema.get("minLength")
                maximum = property_schema.get("maxLength")

                if minimum is not None and len(value) < minimum:
                    raise ToolRuntimeError(
                        f"Argument '{name}' is too short."
                    )

                if maximum is not None and len(value) > maximum:
                    raise ToolRuntimeError(
                        f"Argument '{name}' is too long."
                    )

    def execute(
        self,
        tool_call: dict[str, Any],
    ) -> ToolExecutionResult:
        """
        Validate and execute one model-proposed tool call.

        Invalid requests with a valid call ID produce an error result,
        allowing the agent to return that result to the model.
        """

        if not isinstance(tool_call, dict):
            raise ToolRuntimeError("Tool call must be an object.")

        tool_call_id = tool_call.get("id")

        if not isinstance(tool_call_id, str) or not tool_call_id.strip():
            raise ToolRuntimeError(
                "Tool call is missing a valid ID."
            )

        if tool_call.get("type") != "function":
            return self._failure(
                tool_call_id,
                "",
                "Unsupported tool call type.",
            )

        function = tool_call.get("function")

        if not isinstance(function, dict):
            return self._failure(
                tool_call_id,
                "",
                "Tool call has an invalid function definition.",
            )

        tool_name = function.get("name")

        if not isinstance(tool_name, str) or not tool_name:
            return self._failure(
                tool_call_id,
                "",
                "Tool call is missing a valid function name.",
            )

        tool = self.registry.get(tool_name)

        if tool is None:
            return self._failure(
                tool_call_id,
                tool_name,
                f"Unknown tool: {tool_name}",
            )

        raw_arguments = function.get("arguments")

        if not isinstance(raw_arguments, str):
            return self._failure(
                tool_call_id,
                tool_name,
                "Tool arguments must be a JSON string.",
            )

        try:
            arguments = json.loads(
                raw_arguments,
                parse_constant=self._reject_json_constant,
            )
        except (json.JSONDecodeError, ValueError):
            return self._failure(
                tool_call_id,
                tool_name,
                "Tool arguments contain invalid JSON.",
            )

        if not isinstance(arguments, dict):
            return self._failure(
                tool_call_id,
                tool_name,
                "Tool arguments must decode to a JSON object.",
            )

        try:
            self._validate_arguments(
                tool.parameters,
                arguments,
            )
        except ToolRuntimeError as error:
            return self._failure(
                tool_call_id,
                tool_name,
                str(error),
            )

        try:
            result = tool.handler(**arguments)

            content = self._serialize_result(
                success=True,
                result=result,
            )

            return ToolExecutionResult(
                tool_call_id=tool_call_id,
                tool_name=tool_name,
                content=content,
                success=True,
            )

        except ValueError as error:
            # Expected input-related errors from tools.
            return self._failure(
                tool_call_id,
                tool_name,
                str(error),
            )

        except Exception:
            # Do not expose internal implementation details to the model.
            return self._failure(
                tool_call_id,
                tool_name,
                "Tool execution failed due to an internal error.",
            )
    def get_api_tools(self) -> list[dict[str, Any]]:
        """Expose registered tool definitions to the model client."""

        return self.registry.get_api_tools()
    def get_api_tools(self) -> list[dict[str, Any]]:
        """Expose registered tool definitions to the agent."""

        return self.registry.get_api_tools()
