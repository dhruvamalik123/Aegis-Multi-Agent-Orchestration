from dataclasses import dataclass
from typing import Any, Protocol

from aegis.tools.runtime import ToolRuntime


class ChatModelClient(Protocol):
    """Contract required by an Aegis agent."""

    provider: str
    model: str

    def chat_completion(
        self,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | None = None,
    ) -> dict[str, Any]:
        ...


@dataclass
class AgentResult:
    agent_name: str
    objective: str
    response: str
    provider: str
    model: str
    tool_rounds: int = 0
    tool_calls_handled: int = 0


class AegisAgent:
    """
    Aegis agent with an optional controlled tool-execution loop.

    Responsibilities:
    - Maintain agent identity, role and instructions.
    - Accept an objective.
    - Construct model messages.
    - Request model completions.
    - Interpret proposed tool calls.
    - Delegate execution to the tool runtime.
    - Return a structured result.
    """

    def __init__(
        self,
        name: str,
        role: str,
        instructions: str,
        model_client: ChatModelClient,
        tool_runtime: ToolRuntime | None = None,
        max_tool_rounds: int = 5,
        max_tool_calls_per_round: int = 8,
    ):
        if max_tool_rounds < 0:
            raise ValueError("max_tool_rounds cannot be negative.")

        if max_tool_calls_per_round <= 0:
            raise ValueError(
                "max_tool_calls_per_round must be positive."
            )

        self.name = name
        self.role = role
        self.instructions = instructions
        self.model_client = model_client
        self.tool_runtime = tool_runtime
        self.max_tool_rounds = max_tool_rounds
        self.max_tool_calls_per_round = max_tool_calls_per_round

    def run(self, objective: str) -> AgentResult:
        if not objective or not objective.strip():
            raise ValueError("Agent objective cannot be empty.")

        system_prompt = f"""
You are {self.name}, an AI agent operating within Aegis.

YOUR ROLE:
{self.role}

YOUR INSTRUCTIONS:
{self.instructions}

EXECUTION RULES:
- Focus on the supplied objective.
- Be accurate and explicit about uncertainty.
- Do not invent facts or claim actions you did not perform.
- Organize your response clearly.
- Use available tools when they are appropriate.
- Never claim a tool was executed unless Aegis returned its result.
"""

        messages: list[dict[str, Any]] = [
            {
                "role": "system",
                "content": system_prompt.strip(),
            },
            {
                "role": "user",
                "content": objective.strip(),
            },
        ]

        api_tools = (
            self.tool_runtime.get_api_tools()
            if self.tool_runtime is not None
            else None
        )

        tool_rounds = 0
        tool_calls_handled = 0

        while True:
            assistant_message = self.model_client.chat_completion(
                messages,
                tools=api_tools,
                tool_choice="auto" if api_tools is not None else None,
            )

            if not isinstance(assistant_message, dict):
                raise RuntimeError(
                    "Model client returned an invalid assistant message."
                )

            if assistant_message.get("role") != "assistant":
                raise RuntimeError(
                    "Model response did not contain an assistant message."
                )

            tool_calls = assistant_message.get("tool_calls") or []

            if not isinstance(tool_calls, list):
                raise RuntimeError(
                    "Model returned an invalid tool_calls field."
                )

            # Preserve the complete provider message. In particular,
            # reasoning_content may be required by reasoning models
            # when continuing a tool-enabled conversation.
            messages.append(dict(assistant_message))

            # No tool calls means the model has produced its final answer.
            if not tool_calls:
                response = assistant_message.get("content")

                if not isinstance(response, str):
                    raise RuntimeError(
                        "Model did not return a final text response."
                    )

                return AgentResult(
                    agent_name=self.name,
                    objective=objective,
                    response=response,
                    provider=self.model_client.provider,
                    model=self.model_client.model,
                    tool_rounds=tool_rounds,
                    tool_calls_handled=tool_calls_handled,
                )

            if self.tool_runtime is None:
                raise RuntimeError(
                    "The model requested tools, but this agent "
                    "has no tool runtime."
                )

            if tool_rounds >= self.max_tool_rounds:
                raise RuntimeError(
                    "Agent exceeded the maximum number of tool rounds."
                )

            if len(tool_calls) > self.max_tool_calls_per_round:
                raise RuntimeError(
                    "Model exceeded the maximum number of tool calls "
                    "per round."
                )

            # Validate call IDs before executing any calls in this round.
            call_ids = []

            for call in tool_calls:
                if not isinstance(call, dict):
                    raise RuntimeError(
                        "Model returned an invalid tool call."
                    )

                call_id = call.get("id")

                if not isinstance(call_id, str) or not call_id.strip():
                    raise RuntimeError(
                        "Model returned a tool call without a valid ID."
                    )

                if call_id in call_ids:
                    raise RuntimeError(
                        f"Model returned duplicate tool call ID: {call_id}"
                    )

                call_ids.append(call_id)

            # Execute sequentially for now. Parallel tool execution
            # is intentionally deferred to a later Aegis build.
            for tool_call in tool_calls:
                execution_result = self.tool_runtime.execute(tool_call)

                messages.append(execution_result.to_message())
                tool_calls_handled += 1

            tool_rounds += 1
