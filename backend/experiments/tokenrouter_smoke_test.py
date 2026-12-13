from pathlib import Path
import sys

BACKEND_PATH = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_PATH))

from aegis.model_client import ModelClient


def main():
    client = ModelClient()

    messages = [
        {
            "role": "system",
            "content": (
                "You are the first experimental AI assistant "
                "being developed for Aegis. Be precise and concise."
            ),
        },
        {
            "role": "user",
            "content": (
                "Explain what an AI agent is in three sentences. "
                "Distinguish it from a simple LLM API call."
            ),
        },
    ]

    response = client.generate(messages)

    print(f"Provider: {client.provider}")
    print(f"Model: {client.model}")
    print("\nModel response:\n")
    print(response)


if __name__ == "__main__":
    main()
