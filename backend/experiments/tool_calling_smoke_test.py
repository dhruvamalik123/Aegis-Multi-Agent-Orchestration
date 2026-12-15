import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from aegis.model_client import ModelClient


def main():
    client = ModelClient()

    tools = [
        {
            "type": "function",
            "function": {
                "name": "calculator",
                "description": (
                    "Evaluate a mathematical arithmetic expression."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "description": (
                                "Arithmetic expression to evaluate."
                            ),
                        }
                    },
                    "required": ["expression"],
                },
            },
        }
    ]

    messages = [
        {
            "role": "system",
            "content": (
                "You are an assistant with access to a calculator tool. "
                "You must use the calculator for arithmetic. "
                "Do not calculate the answer yourself."
            ),
        },
        {
            "role": "user",
            "content": (
                "Calculate (125 * 48) + 12 using the calculator."
            ),
        },
    ]

    message = client.chat_completion(
        messages,
        tools=tools,
        tool_choice="auto",
    )

    print("=" * 60)
    print("PROVIDER:", client.provider)
    print("MODEL:", client.model)
    print("=" * 60)

    print("\nRAW ASSISTANT MESSAGE:\n")
    print(json.dumps(message, indent=2, ensure_ascii=False))

    tool_calls = message.get("tool_calls", [])

    if tool_calls:
        print("\nSUCCESS: Model proposed a tool call.")
    else:
        print("\nNO TOOL CALL: Model returned a normal response.")

    print("=" * 60)


if __name__ == "__main__":
    main()