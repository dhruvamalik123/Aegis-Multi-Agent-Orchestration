from dataclasses import dataclass
from typing import Protocol


class ChatModelClient(Protocol):
    """
    Contract required by an Aegis agent.

    Any provider client implementing this interface can be used.
    """

    provider: str
    model: str

    def generate(self, messages: list[dict[str, str]]) -> str:
        ...


@dataclass
class AgentResult:
    agent_name: str
    objective: str
    response: str
    provider: str
    model: str


class AegisAgent:
    """
    Basic Aegis agent.

    Responsibilities:
    - Maintain agent identity.
    - Maintain role and instructions.
    - Accept an objective.
    - Construct model messages.
    - Execute the model request.
    - Return a structured result.
    """

    def __init__(
        self,
        name: str,
        role: str,
        instructions: str,
        model_client: ChatModelClient,
    ):
        self.name = name
        self.role = role
        self.instructions = instructions
        self.model_client = model_client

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
"""

        messages = [
            {
                "role": "system",
                "content": system_prompt.strip(),
            },
            {
                "role": "user",
                "content": objective.strip(),
            },
        ]

        response = self.model_client.generate(messages)

        return AgentResult(
            agent_name=self.name,
            objective=objective,
            response=response,
            provider=self.model_client.provider,
            model=self.model_client.model,
        )
