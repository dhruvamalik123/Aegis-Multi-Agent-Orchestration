from aegis.agent import AegisAgent
from aegis.model_client import ModelClient
from aegis.tools.builtins import create_default_tool_registry
from aegis.tools.runtime import ToolRuntime


def main():
    model_client = ModelClient()

    tool_registry = create_default_tool_registry()
    tool_runtime = ToolRuntime(tool_registry)

    researcher = AegisAgent(
        name="AegisResearcher",
        role="Technical assistant with access to arithmetic tools.",
        instructions=(
            "Use available tools when they are appropriate. "
            "For arithmetic, use the calculator rather than calculating "
            "the answer mentally. Explain the result clearly."
        ),
        model_client=model_client,
        tool_runtime=tool_runtime,
    )

    objective = (
        "Calculate (125 * 48) + 12 using the calculator. "
        "Show the expression and explain the result."
    )

    result = researcher.run(objective)

    print("=" * 65)
    print(f"AGENT: {result.agent_name}")
    print(f"PROVIDER: {result.provider}")
    print(f"MODEL: {result.model}")
    print(f"TOOL ROUNDS: {result.tool_rounds}")
    print(f"TOOL CALLS HANDLED: {result.tool_calls_handled}")
    print("=" * 65)

    print("\nOBJECTIVE:\n")
    print(result.objective)

    print("\nAGENT RESPONSE:\n")
    print(result.response)

    print("\n" + "=" * 65)


if __name__ == "__main__":
    main()
