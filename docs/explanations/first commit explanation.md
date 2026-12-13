# **Aegis Build 1 — Understanding what we've built**

Your output confirms that both experiments are working. You've now completed the first meaningful milestone: **Aegis can communicate with an external LLM provider through Python, and it can wrap that model connection in a basic agent abstraction.**

Let's examine exactly what happened, what each component does, what we have learned, and—equally importantly—what we have not built yet.

# **1. What actually happened when you ran the commands?**

You executed two different programs. They use the same model provider, but they demonstrate two different architectural concepts.

## **Experiment A: Direct model communication**

Command:

```bash
python backend/experiments/tokenrouter_smoke_test.py
```

This is a connectivity and integration experiment.

The execution path was:

<div align="center">

**tokenrouter_smoke_test.py**  
Creates a test conversation

↓

**ModelClient**  
Loads configuration and constructs the HTTP request

↓

**TokenRouter API**  
Receives authenticated request

↓

**DeepSeek V4.1 Flash**  
Processes messages and generates tokens

↓

**Python receives generated text**

</div>

Let's break down the process.

**Step 1 — Load configuration**

The model client reads your `.env` file and obtains:

- `TOKENROUTER_API_KEY`
- `TOKENROUTER_API_URL`
- `TOKENROUTER_MODEL`
- `TOKENROUTER_TIMEOUT`

This means your program doesn't need to hardcode credentials or model settings.

**Step 2 — Construct the conversation**

The smoke test creates two messages:

```python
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
```

These roles have different purposes:

| Role        | Purpose                                             |
| ----------- | --------------------------------------------------- |
| `system`    | Instructions that establish the model's behavior    |
| `user`      | The request the model should answer                 |
| `assistant` | A previous model response                           |
| `tool`      | A tool execution result in supported tool workflows |

At this point, we only use system and user messages.

**Step 3 — Send an HTTP request**

The client converts the Python dictionary into JSON and sends it to:

```text
https://api.tokenrouter.com/v1/chat/completions
```

It includes the API key in the authorization header.

**Step 4 — Model inference**

TokenRouter receives the request, routes it to your selected model, and the model generates a response.

The model doesn't know anything about your Python project, your computer, or Aegis's architecture. It receives the supplied conversation and generates an answer.

**Step 5 — Parse the response**

The client extracts:

```python
result["choices"][0]["message"]["content"]
```

This is the generated assistant message.

The smoke test prints it to your terminal.

The important learning outcome: you've established that Aegis can communicate with a remote model using a standard chat-completions interface.

## **Experiment B: Running an Aegis agent**

Command:

```bash
python backend/run_agent.py
```

This experiment introduces an additional abstraction.

The execution path is:

<div align="center">

**run_agent.py**  
Creates the model client and researcher agent

↓

**AegisAgent**  
Builds instructions and prepares the objective

↓

**ModelClient**  
Sends messages to TokenRouter

↓

**DeepSeek**  
Generates the technical explanation

↓

**AgentResult**  
Returns structured execution information

</div>

Notice the difference.

In Experiment A, you directly prepared a conversation and called the model.

In Experiment B, you created an agent object, gave it an identity and instructions, and asked it to execute an objective.

The agent handled the message construction for you.

# **2. Understanding each file we created**

Let's examine the project structure.

```text
D:\Aegis
│
├── .env
├── .env.example
├── .gitignore
│
└── backend
    ├── requirements.txt
    ├── run_agent.py
    │
    ├── aegis
    │   ├── __init__.py
    │   ├── agent.py
    │   └── model_client.py
    │
    └── experiments
        └── tokenrouter_smoke_test.py
```

Here is the responsibility of each file.

## **A. Configuration files**

### `.env`

Private configuration

This contains the actual settings used by your application:

```dotenv
TOKENROUTER_API_KEY=your_actual_key
TOKENROUTER_API_URL=https://api.tokenrouter.com/v1/chat/completions
TOKENROUTER_MODEL=deepseek/deepseek-v4.1-flash-1017-free
TOKENROUTER_TIMEOUT=60
```

Its purpose is to separate configuration from application code.

For example, if you want to change models, you can change the model name here instead of modifying Python files.

It should never be committed to Git because it contains your API key.

### `.env.example`

This is a template containing the configuration variables without your actual secrets.

It tells another developer—or your future self—which settings must be configured to run Aegis.

It can safely be committed to Git.

### `.gitignore`

This tells Git which files and directories should not be tracked.

It should exclude at least:

```gitignore
.env
.venv/
__pycache__/
*.py[cod]
```

The important distinction is:

- `.env`: actual private configuration.
- `.env.example`: configuration template.
- `.gitignore`: rules governing what Git tracks.

## **B. Python dependencies**

### `backend/requirements.txt`

Currently:

```text
python-dotenv>=1.0,<2.0
```

This declares an external Python dependency.

We use `python-dotenv` because Python does not automatically read `.env` files.

The package provides:

```python
from dotenv import load_dotenv
```

And then:

```python
load_dotenv(env_path)
```

This loads variables into the process environment, where they can be accessed using:

```python
os.getenv("TOKENROUTER_API_KEY")
```

The version range allows compatible updates within the 1.x release series.

Your `.venv` is the isolated Python environment where the dependency is installed. It keeps Aegis's packages separate from other Python projects on your computer.

## **C. The model communication layer**

### `backend/aegis/model_client.py`

Core component

This is currently the most important infrastructure file.

It is responsible for communicating with TokenRouter.

It contains three main components.

**1.&#x20;**`IPv4HTTPSConnection`

This is your custom networking implementation.

Normally, Python's HTTPS connection machinery handles DNS resolution and chooses an available network address.

Your implementation explicitly requests IPv4 addresses:

```python
addresses = socket.getaddrinfo(
    self.host,
    self.port,
    socket.AF_INET,
    socket.SOCK_STREAM,
)
```

`socket.AF_INET` restricts resolution to IPv4.

It then tries the returned addresses until it establishes a connection.

Once connected, it wraps the socket with TLS:

```python
self.sock = self._context.wrap_socket(
    self.sock,
    server_hostname=server_hostname,
)
```

This is important because we are still using HTTPS encryption and hostname verification.

Why did we preserve this?

Because you already demonstrated that your TokenRouter connection works with this implementation. We don't want to replace working networking behavior without a reason.

**2.&#x20;**`IPv4HTTPSHandler`

This connects your custom HTTPS connection to Python's URL-opening mechanism.

```python
class IPv4HTTPSHandler(HTTPSHandler):
    def https_open(self, request):
        return self.do_open(
            IPv4HTTPSConnection,
            request,
            context=self._context,
        )
```

It tells Python to use your IPv4 connection whenever it handles an HTTPS request through this handler.

**3.&#x20;**`ModelClient`

This is the actual interface used by the rest of Aegis.

Its constructor:

- Finds the project root.
- Loads `.env`.
- Reads the API credentials.
- Reads the provider URL and model.
- Checks that required configuration exists.
- Creates the HTTP opener.

Its main method is:

```python
def generate(self, messages: list[dict[str, str]]) -> str:
```

This method accepts a conversation and returns generated text.

Internally, it:

1. Builds the JSON payload.
2. Creates an HTTP POST request.
3. Adds the authentication header.
4. Sends the request using your IPv4 HTTPS handler.
5. Receives the response.
6. Parses the JSON.
7. Extracts the assistant's message.
8. Returns the generated text.

It also handles HTTP errors, connection errors, timeouts and unexpected response structures.

**Why is this separation important?**

Imagine we later want to use:

- TokenRouter.
- Your local llama.cpp server.
- Another cloud provider.
- A different model API.

We don't want every agent to contain its own HTTP, authentication and response-parsing code.

The model client gives the rest of Aegis one consistent way to request model output.

## **D. The agent layer**

### `backend/aegis/agent.py`

Core component

This file defines the first Aegis agent.

It contains two important definitions.

**1.&#x20;**`ChatModelClient`

```python
class ChatModelClient(Protocol):
    provider: str
    model: str

    def generate(self, messages: list[dict[str, str]]) -> str:
        ...
```

This is a Python `Protocol`.

A protocol describes what an object must provide to be compatible with an interface.

It does not implement model communication.

It says:

"Any model client used by this agent must expose a provider, a model and a generate method."

Our `ModelClient` satisfies this contract.

This is an example of structural typing: Python cares about the available methods and attributes, not whether the class explicitly inherits from `ChatModelClient`.

**2.&#x20;**`AgentResult`

```python
@dataclass
class AgentResult:
    agent_name: str
    objective: str
    response: str
    provider: str
    model: str
```

This is a data structure representing the outcome of an agent execution.

Instead of returning an ordinary string, the agent returns an object containing:

- Which agent ran.
- What objective it received.
- What response it generated.
- Which provider was used.
- Which model generated the response.

This is useful because eventually an orchestrator will need to inspect and manage results from multiple agents.

**3.&#x20;**`AegisAgent`

This is the actual agent class.

Its constructor accepts:

```python
AegisAgent(
    name,
    role,
    instructions,
    model_client,
)
```

These parameters define the agent's identity and behavior.

For example:

```python
name="AegisResearcher",
role="Research and technical analysis specialist.",
```

The instructions describe how the agent should approach its work.

Its `run()` method is where execution happens.

First, it checks that the objective isn't empty.

Then it constructs a system prompt using the agent's identity, role, instructions and execution rules.

It creates a conversation:

```python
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
```

Then it calls:

```python
response = self.model_client.generate(messages)
```

This is the critical handoff.

The agent doesn't communicate with TokenRouter directly. It delegates model communication to the model client.

Finally, it creates and returns an `AgentResult`.

## **E. The experiment**

### `backend/experiments/tokenrouter_smoke_test.py`

This is our integration experiment.

A smoke test is a basic test designed to establish that a system or component works at a fundamental level.

It:

1. Makes the backend importable.
2. Imports `ModelClient`.
3. Creates a model client.
4. Builds a simple conversation.
5. Calls `generate()`.
6. Prints the provider, model and response.

It deliberately bypasses the agent layer.

Why?

Because if the agent fails, we need to know whether the problem is in the agent or in model communication.

The smoke test gives us a way to test model communication independently.

## **F. The application entry point**

### `backend/run_agent.py`

This is the program that actually creates and executes our first agent.

It performs four operations.

**1. Create the model client**

```python
model_client = ModelClient()
```

This initializes the TokenRouter connection configuration.

**2. Create the agent**

```python
researcher = AegisAgent(
    name="AegisResearcher",
    role="Research and technical analysis specialist.",
    instructions=(...),
    model_client=model_client,
)
```

This gives the agent its identity, responsibilities and model connection.

**3. Define the objective**

```python
objective = (
    "Explain how a multi-agent orchestration platform works. ..."
)
```

The objective is the task we want the agent to perform.

**4. Execute the agent**

```python
result = researcher.run(objective)
```

The agent constructs the prompt, sends it through the model client, receives the response and returns a structured result.

The rest of the file prints that result.

# **3. What did we actually learn?**

There are several important software-engineering and AI concepts in this first build.

| Concept                   | What you learned                                    | Where                         |
| ------------------------- | --------------------------------------------------- | ----------------------------- |
| API integration           | How Python communicates with an LLM provider        | `model_client.py`             |
| HTTP and HTTPS            | Requests, headers, JSON, TLS and response handling  | `model_client.py`             |
| Authentication            | How an API key is supplied securely                 | `.env`                        |
| Environment configuration | Separating configuration from code                  | `.env`, `.env.example`        |
| Networking                | IPv4 DNS resolution and socket connections          | `model_client.py`             |
| Prompt engineering        | Separating system instructions from user objectives | `agent.py`                    |
| Object-oriented design    | Representing an agent as a Python class             | `agent.py`                    |
| Abstraction               | Separating model communication from agent behavior  | `agent.py`, `model_client.py` |
| Interfaces                | Defining requirements with Python Protocol          | `agent.py`                    |
| Structured results        | Returning a typed result instead of plain text      | `AgentResult`                 |
| Dependency management     | Isolating and declaring Python packages             | `.venv`, `requirements.txt`   |
| Testing                   | Testing model communication independently           | `tokenrouter_smoke_test.py`   |

## **4. An important distinction: what we have versus what we haven't built**

Your second output is a good example of an LLM explaining how a sophisticated multi-agent system works.

However, that explanation describes capabilities of a typical multi-agent platform—not capabilities that our current Aegis implementation already possesses.

Our current implementation does this:

**Current implementation**

Working

- Agent identity and role.
- System instructions.
- Objective intake.
- Model communication.
- Structured execution result.
- Provider/model identification.

  **Not implemented yet**
- Autonomous reasoning loop.
- Tool discovery and execution.
- Agent memory.
- Multiple collaborating agents.
- Orchestrator and task scheduling.
- Parallel execution.
- Persistent execution history.
- Model selection and routing.
- Human approval and intervention.

There is one especially important point here.

**Our current&#x20;**`AegisAgent`**&#x20;is a basic single-call agent wrapper, not yet a fully autonomous agent.**

It receives an objective, makes one model call and returns the answer.

It does not independently decide to call another model, use a tool, observe the result and continue working.

That distinction is important because it tells us exactly what to build next.

# **5. Understanding the output you received**

Let's examine the second output specifically.

```text
AGENT: AegisResearcher
PROVIDER: TokenRouter
MODEL: deepseek/deepseek-v4.1-flash-1017-free
```

These values came from our `AgentResult` object, not from the model's generated explanation.

This is an important distinction:

- `AGENT` identifies the Python agent instance.
- `PROVIDER` identifies the model client.
- `MODEL` identifies the configured model.

Then:

```text
OBJECTIVE:
Explain how a multi-agent orchestration platform works...
```

This is the exact objective passed to `researcher.run()`.

Finally:

```text
AGENT RESPONSE:
...
```

This is the text generated by DeepSeek.

The Markdown formatting, tables and code blocks were generated as text by the model. Our Python application simply printed that text to the terminal.

There was no special Markdown renderer, no web search, no research tool and no other agent involved.

DeepSeek generated the explanation using the context supplied in its system and user messages.

## **6. How much of the execution is actually stateful?**

This is another important concept.

Consider:

```python
researcher.run("Explain multi-agent systems.")
researcher.run("Explain neural networks.")
```

Although both calls use the same `researcher` Python object, the second call does not automatically receive the first conversation.

Why?

Because our `run()` method creates a new `messages` list every time.

We don't currently save previous messages or append previous responses to subsequent requests.

There are actually three different types of state to understand:

| State              | Meaning                                          | Current Aegis |
| ------------------ | ------------------------------------------------ | ------------- |
| Object state       | Agent's Python attributes, such as name and role | Yes           |
| Conversation state | Previous messages and responses                  | No            |
| Persistent state   | Information saved across application restarts    | No            |

This distinction will become important when we introduce agent memory.

## **7. What are the most important architectural decisions we've made?**

Even though the implementation is small, we've established some useful foundations.

**Decision 1: Separate the agent from the model provider.**

An agent should not need to know how to authenticate with TokenRouter or send HTTP requests.

**Decision 2: Keep provider configuration outside the code.**

We can change models and credentials without modifying the agent.

**Decision 3: Give agents defined identities and responsibilities.**

We can eventually create different specialists without duplicating the entire execution system.

**Decision 4: Return structured results.**

An orchestrator will eventually need more than a block of generated text. It will need to know which agent ran, what it was assigned, what happened and what result was produced.

**Decision 5: Test components independently.**

We can test model connectivity separately from agent behavior. Later, we can test orchestration independently from model inference using mock clients.

These decisions give us a useful foundation without committing us to a complicated framework.

# **8. What should we build next?**

I don't recommend jumping straight into three collaborating agents.

We should first understand how an agent can do something beyond generating text.

The next milestone should be:

> **Next learning milestone**

### Build 1.2 — First tool-enabled agent

Give `AegisResearcher` access to one simple tool: a calculator.

<div align="center">

**User objective**  
"Calculate the compound interest on $10,000..."

↓

**AegisAgent**  
Sends the objective and available tool definitions

↓

**DeepSeek**  
Decides whether to request the calculator

↓

**Tool request**  
Structured function name and arguments

↓

**Tool runtime**  
Validates and executes the calculator

↓

**Tool result returned to model**

↓

**Final agent response**

</div>

#### What you'll learn

- How models request tool calls.
- How function calling works.
- Why a model doesn't execute Python code itself.
- How an agent interprets tool requests.
- How the runtime executes and returns results.
- How an execution loop works.

This will be our first real step toward an agent that can take actions.

After that, we'll add execution limits, error handling and multiple tools before moving to multiple agents.

**One final takeaway:** We have not built a multi-agent platform yet. We have built its first two foundational pieces: a working model integration and a basic agent abstraction. Now we can start adding the behavior that makes an agent meaningfully different from a simple LLM API call.