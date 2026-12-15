from aegis.tools.calculator import calculator
from aegis.tools.registry import ToolDefinition, ToolRegistry


def create_default_tool_registry() -> ToolRegistry:
    """Create the initial Aegis registry with built-in tools."""

    registry = ToolRegistry()

    registry.register(
        ToolDefinition(
            name="calculator",
            description=(
                "Evaluate a basic arithmetic expression and return "
                "the numerical result."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": (
                            "Arithmetic expression to evaluate."
                        ),
                        "minLength": 1,
                        "maxLength": 256,
                    }
                },
                "required": ["expression"],
                "additionalProperties": False,
            },
            handler=calculator,
        )
    )

    return registry