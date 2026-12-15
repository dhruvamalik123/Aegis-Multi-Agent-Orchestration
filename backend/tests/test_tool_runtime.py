import json
import unittest

from aegis.tools.builtins import create_default_tool_registry
from aegis.tools.registry import ToolDefinition, ToolRegistry
from aegis.tools.runtime import ToolRuntime, ToolRuntimeError


class ToolRuntimeTests(unittest.TestCase):

    def setUp(self):
        self.registry = create_default_tool_registry()
        self.runtime = ToolRuntime(self.registry)

    def make_call(
        self,
        arguments,
        name="calculator",
        call_id="call_test_123",
    ):
        return {
            "id": call_id,
            "type": "function",
            "function": {
                "name": name,
                "arguments": json.dumps(arguments),
            },
        }

    def test_calculator_executes_successfully(self):
        result = self.runtime.execute(
            self.make_call({
                "expression": "(125 * 48) + 12"
            })
        )

        self.assertTrue(result.success)

        payload = json.loads(result.content)

        self.assertTrue(payload["ok"])
        self.assertEqual(payload["result"], 6012)

    def test_tool_call_id_is_preserved(self):
        result = self.runtime.execute(
            self.make_call(
                {"expression": "2 + 2"},
                call_id="call_original_id",
            )
        )

        message = result.to_message()

        self.assertEqual(
            message["tool_call_id"],
            "call_original_id",
        )
        self.assertEqual(message["role"], "tool")

    def test_unknown_tool_is_rejected(self):
        result = self.runtime.execute(
            self.make_call(
                {"expression": "2 + 2"},
                name="unknown_tool",
            )
        )

        self.assertFalse(result.success)
        self.assertIn("Unknown tool", result.content)

    def test_invalid_json_is_rejected(self):
        call = self.make_call({"expression": "2 + 2"})
        call["function"]["arguments"] = "{invalid json}"

        result = self.runtime.execute(call)

        self.assertFalse(result.success)
        self.assertIn("invalid JSON", result.content)

    def test_arguments_must_be_an_object(self):
        call = self.make_call({"expression": "2 + 2"})
        call["function"]["arguments"] = "[1, 2, 3]"

        result = self.runtime.execute(call)

        self.assertFalse(result.success)
        self.assertIn("JSON object", result.content)

    def test_missing_argument_is_rejected(self):
        result = self.runtime.execute(
            self.make_call({})
        )

        self.assertFalse(result.success)
        self.assertIn("Missing required argument", result.content)

    def test_unexpected_argument_is_rejected(self):
        result = self.runtime.execute(
            self.make_call({
                "expression": "2 + 2",
                "extra": "not allowed",
            })
        )

        self.assertFalse(result.success)
        self.assertIn("Unexpected argument", result.content)

    def test_wrong_argument_type_is_rejected(self):
        result = self.runtime.execute(
            self.make_call({
                "expression": 123
            })
        )

        self.assertFalse(result.success)
        self.assertIn("must be of type string", result.content)

    def test_tool_execution_error_is_returned(self):
        result = self.runtime.execute(
            self.make_call({
                "expression": "10 / 0"
            })
        )

        self.assertFalse(result.success)

        payload = json.loads(result.content)

        self.assertFalse(payload["ok"])
        self.assertIn("Arithmetic error", payload["error"])

    def test_missing_tool_call_id_raises_error(self):
        call = self.make_call({"expression": "2 + 2"})
        del call["id"]

        with self.assertRaises(ToolRuntimeError):
            self.runtime.execute(call)

    def test_unsupported_call_type_is_rejected(self):
        call = self.make_call({"expression": "2 + 2"})
        call["type"] = "other"

        result = self.runtime.execute(call)

        self.assertFalse(result.success)

    def test_registry_exposes_model_tool_definition(self):
        tools = self.registry.get_api_tools()

        self.assertEqual(len(tools), 1)
        self.assertEqual(tools[0]["type"], "function")
        self.assertEqual(
            tools[0]["function"]["name"],
            "calculator",
        )

    def test_duplicate_registration_is_rejected(self):
        tool = self.registry.get("calculator")

        with self.assertRaises(ValueError):
            self.registry.register(tool)


if __name__ == "__main__":
    unittest.main()