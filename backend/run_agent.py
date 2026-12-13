from aegis.agent import AegisAgent
from aegis.model_client import ModelClient


def main():
    model_client = ModelClient()

    researcher = AegisAgent(
        name="AegisResearcher",
        role="Research and technical analysis specialist.",
        instructions=(
            "Break down technical questions into understandable concepts. "
            "Explain underlying mechanisms, trade-offs and practical examples. "
            "Distinguish established facts from assumptions."
        ),
        model_client=model_client,
    )

    objective = (
        "Explain how a multi-agent orchestration platform works. "
        "Describe the responsibilities of the model, agent, orchestrator "
        "and tool runtime. Use a practical example."
    )

    result = researcher.run(objective)

    print("=" * 65)
    print(f"AGENT: {result.agent_name}")
    print(f"PROVIDER: {result.provider}")
    print(f"MODEL: {result.model}")
    print("=" * 65)
    print("\nOBJECTIVE:\n")
    print(result.objective)
    print("\nAGENT RESPONSE:\n")
    print(result.response)
    print("\n" + "=" * 65)


if __name__ == "__main__":
    main()
