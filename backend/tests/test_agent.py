import copy
import json
import unittest

from aegis.agent import AegisAgent
from aegis.tools.builtins import create_default_tool_registry
from aegis.tools.runtime import ToolRuntime


class FakeModelClient:
    """Deterministic model client for agent tests."""

    provider = "TestProvider"
    model = "TestModel"

    def __init__(self, responses):
        self.responses = list(responses)
        self.requests = []

    def chat_completion(
        self,
        messages,
        *,
        tools=None,
        tool_choice=None,
    ):
        self.requests.append({
            "messages": copy.deepcopy(messages),
            "tools": copy.deepcopy(tools),
            "tool_choice": tool_choice,
        })

        if not self.responses:
            raise AssertionError("No fake model response remaining.")

        return self.responses.pop(0)


def calculator_call(
    expression="(125 * 48) + 12",
    call_id="call_calculator_1",
):
    return {
        "id": call_id,
        "type": "function",
        "function": {
            "name": "calculator",
            "arguments": json.dumps({
                "expression": expression
            }),
        },
    }


class AgentTests(unittest.TestCase):

    def setUp(self):
        registry = create_default_tool_registry()
        self.runtime = ToolRuntime(registry)

    def test_agent_returns_normal_text_response(self):
        client = FakeModelClient([
            {
                "role": "assistant",
                "content": "This is a normal response.",
                "tool_calls": None,
            }
        ])

        agent = AegisAgent(
            name="TestAgent",
            role="General assistant.",
            instructions="Answer clearly.",
            model_client=client,
        )

        result = agent.run("Explain a concept.")

        self.assertEqual(
            result.response,
            "This is a normal response.",
        )
        self.assertEqual(result.tool_rounds, 0)
        self.assertEqual(result.tool_calls_handled, 0)
        self.assertIsNone(client.requests[0]["tools"])

    def test_agent_executes_calculator_and_continues(self):
        client = FakeModelClient([
            {
                "role": "assistant",
                "content": None,
                "reasoning_content": "Provider continuation data.",
                "tool_calls": [
                    calculator_call()
                ],
            },
            {
                "role": "assistant",
                "content": "The result is 6012.",
                "reasoning_content": "Final response metadata.",
                "tool_calls": None,
            },
        ])

        agent = AegisAgent(
            name="TestAgent",
            role="Calculation assistant.",
            instructions="Use the calculator for arithmetic.",
            model_client=client,
            tool_runtime=self.runtime,
        )

        result = agent.run(
            "Calculate (125 * 48) + 12."
        )

        self.assertEqual(result.response, "The result is 6012.")
        self.assertEqual(result.tool_rounds, 1)
        self.assertEqual(result.tool_calls_handled, 1)

        # The model received the calculator definition.
        first_request = client.requests[0]

        self.assertEqual(first_request["tool_choice"], "auto")
        self.assertEqual(
            first_request["tools"][0]["function"]["name"],
            "calculator",
        )

        # The second request contains the original assistant message
        # and the matching tool result.
        second_messages = client.requests[1]["messages"]

        assistant_history = second_messages[-2]
        tool_history = second_messages[-1]

        self.assertEqual(
            assistant_history["reasoning_content"],
            "Provider continuation data.",
        )
        self.assertEqual(
            assistant_history["tool_calls"][0]["id"],
            "call_calculator_1",
        )

        self.assertEqual(tool_history["role"], "tool")
        self.assertEqual(
            tool_history["tool_call_id"],
            "call_calculator_1",
        )

        tool_payload = json.loads(tool_history["content"])

        self.assertEqual(tool_payload["result"], 6012)
        self.assertTrue(tool_payload["ok"])

    def test_agent_returns_tool_failure_to_model(self):
        unknown_call = {
            "id": "call_unknown_1",
            "type": "function",
            "function": {
                "name": "unknown_tool",
                "arguments": "{}",
            },
        }

        client = FakeModelClient([
            {
                "role": "assistant",
                "content": None,
                "reasoning_content": "Provider continuation data.",
                "tool_calls": [unknown_call],
            },
            {
                "role": "assistant",
                "content": "I could not execute that tool.",
                "tool_calls": None,
            },
        ])

        agent = AegisAgent(
            name="TestAgent",
            role="General assistant.",
            instructions="Use tools when appropriate.",
            model_client=client,
            tool_runtime=self.runtime,
        )

        result = agent.run("Use an unavailable tool.")

        self.assertEqual(
            result.response,
            "I could not execute that tool.",
        )

        tool_message = client.requests[1]["messages"][-1]
        payload = json.loads(tool_message["content"])

        self.assertEqual(tool_message["tool_call_id"], "call_unknown_1")
        self.assertFalse(payload["ok"])
        self.assertIn("Unknown tool", payload["error"])

    def test_agent_enforces_tool_round_limit(self):
        client = FakeModelClient([
            {
                "role": "assistant",
                "content": None,
                "reasoning_content": "First round.",
                "tool_calls": [calculator_call("2 + 2", "call_1")],
            },
            {
                "role": "assistant",
                "content": None,
                "reasoning_content": "Second round.",
                "tool_calls": [calculator_call("3 + 3", "call_2")],
            },
        ])

        agent = AegisAgent(
            name="TestAgent",
            role="Calculation assistant.",
            instructions="Use the calculator.",
            model_client=client,
            tool_runtime=self.runtime,
            max_tool_rounds=1,
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "maximum number of tool rounds",
        ):
            agent.run("Perform calculations.")

        # The first tool round was executed. The second was blocked.
        self.assertEqual(len(client.requests), 2)

    def test_agent_enforces_tool_call_limit_per_round(self):
        client = FakeModelClient([
            {
                "role": "assistant",
                "content": None,
                "reasoning_content": "Multiple calls.",
                "tool_calls": [
                    calculator_call("2 + 2", "call_1"),
                    calculator_call("3 + 3", "call_2"),
                ],
            }
        ])

        agent = AegisAgent(
            name="TestAgent",
            role="Calculation assistant.",
            instructions="Use the calculator.",
            model_client=client,
            tool_runtime=self.runtime,
            max_tool_calls_per_round=1,
        )

        with self.assertRaisesRegex(
            RuntimeError,
            "maximum number of tool calls",
        ):
            agent.run("Perform two calculations.")

    def test_agent_rejects_invalid_objective(self):
        client = FakeModelClient([])

        agent = AegisAgent(
            name="TestAgent",
            role="General assistant.",
            instructions="Answer clearly.",
            model_client=client,
        )

        with self.assertRaises(ValueError):
            agent.run("   ")


if __name__ == "__main__":
    unittest.main()