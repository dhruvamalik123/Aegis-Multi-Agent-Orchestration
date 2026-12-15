# Aegis — Build 1.2: The Tool-Enabled Agent

> **Learning milestone:** Build 1.2  
> **Status:** Implemented, unit-tested, and live integration-tested  
> **Provider:** TokenRouter  
> **Model:** `deepseek/deepseek-v4.1-flash-1017-free`  
> **First registered tool:** `calculator`

Build 1.2 takes Aegis beyond a basic model-connected agent. The agent can now receive a user objective, ask a model what action should be taken, validate a proposed tool call, execute an approved registered tool, return the result to the model, and continue until the model produces a final answer.

The most important principle introduced in this milestone is:

**The model proposes an action. Aegis validates and executes it. The model receives the result and continues.**

The model does not directly execute Python functions or receive unrestricted access to the host computer.

---

## Contents

1. [What changed from Build 1.1](#1-what-changed-from-build-11)
2. [The three fundamental responsibilities](#2-the-three-fundamental-responsibilities)
3. [The complete tool-call lifecycle](#3-the-complete-tool-call-lifecycle)
4. [What happens when a tool call fails](#4-what-happens-when-a-tool-call-fails)
5. [Understanding the implementation files](#5-understanding-the-implementation-files)
6. [The calculator and Abstract Syntax Trees](#6-the-calculator-and-abstract-syntax-trees)
7. [The tool registry](#7-the-tool-registry)
8. [The tool runtime and execution boundary](#8-the-tool-runtime-and-execution-boundary)
9. [The agent execution loop](#9-the-agent-execution-loop)
10. [Why the original example was preserved](#10-why-the-original-example-was-preserved)
11. [Testing strategy and verified result](#11-testing-strategy-and-verified-result)
12. [Engineering concepts learned](#12-engineering-concepts-learned)
13. [Current capabilities and limitations](#13-current-capabilities-and-limitations)
14. [Architecture decisions](#14-architecture-decisions)
15. [Repository structure](#15-repository-structure)
16. [Milestone verification and commit](#16-milestone-verification-and-commit)
17. [What comes next](#17-what-comes-next)
18. [Key takeaways](#18-key-takeaways)

---

## 1. What changed from Build 1.1

In Build 1.1, Aegis had a basic model-connected agent. It accepted an objective, constructed a system message and a user message, sent those messages to the model, and returned the model's text response.

The execution pattern was essentially:

```python
response = self.model_client.generate(messages)
return response
```

That was a single request followed by a single response. The model could explain what it would do, but it had no application-controlled mechanism to perform an external action and observe the result.

Build 1.2 introduces a tool execution loop:

1. The agent sends the objective and available tool definitions to the model.
2. The model decides whether a tool is appropriate.
3. If a tool is requested, the agent passes the request to the tool runtime.
4. The runtime validates the request and invokes the registered handler.
5. The agent appends the tool result to the conversation.
6. The model receives the result and continues.
7. When the model no longer requests tools, the agent returns its final answer.

This is the fundamental difference between a simple model request and a tool-enabled agent: the agent now controls a multi-step interaction rather than returning the first model response.

### Build 1.1 compared with Build 1.2

| Capability | Build 1.1 | Build 1.2 |
|---|---|---|
| Model connection | Yes | Yes |
| Agent identity, role, and instructions | Yes | Yes |
| User objective intake | Yes | Yes |
| Structured agent result | Yes | Yes |
| Model-proposed tool calls | No | Yes |
| Tool registry | No | Yes |
| Tool argument validation | No | Yes |
| Controlled tool execution | No | Yes |
| Tool result returned to model | No | Yes |
| Repeated model/tool interaction | No | Yes |
| Execution limits | No tool loop | Bounded tool rounds and calls |
| Persistent memory | No | No |
| Multi-agent orchestration | No | No |

---

## 2. The three fundamental responsibilities

A tool-enabled agent involves three distinct responsibilities. They work together, but they are not interchangeable.

### 2.1 Language model

The language model interprets the objective, reasons about the next step, generates text, and may propose a tool call.

It does **not** directly invoke the Python calculator in our application. It returns a structured request describing the operation it wants Aegis to perform.

### 2.2 Agent

The agent manages the interaction with the model and controls the execution flow.

It constructs the conversation, sends model requests, checks whether the response contains tool calls, delegates requests to the runtime, adds tool results to the conversation, and decides whether to continue or return a final answer.

The agent is the control-flow layer.

### 2.3 Tool runtime and tools

The tool runtime validates and dispatches the operation requested by the model. The actual tool handler performs the work.

For example, the runtime validates a calculator request and invokes the Python function in `calculator.py`. The calculator returns a numerical value; the runtime packages it into a structured result.

The tool performs the actual operation. The runtime controls how the operation is selected and invoked.

### Responsibility summary

| Component | Responsibility | Does it execute the calculator? |
|---|---|---:|
| Language model | Proposes the calculator call | No |
| Agent | Controls the model/tool interaction | No, it delegates |
| Tool registry | Defines which tools are available | No |
| Tool runtime | Validates and dispatches the request | It invokes the handler |
| Calculator | Performs arithmetic | Yes |

> **Remember:** A model is not an agent. The agent controls the execution loop. A tool definition is not a tool execution. The runtime validates and invokes the handler.

---

## 3. The complete tool-call lifecycle

The live example objective was:

```text
Calculate (125 * 48) + 12 using the calculator.
Show the expression and explain the result.
```

The complete lifecycle is shown below.

### 3.1 Tool-execution flowchart image

The following image is the rendered overview of the execution and failure paths. It is stored separately in `docs/images/` so it can be reused in other Aegis documentation.

![Aegis Build 1.2 tool execution flowchart](../images/build_1_2_tool_execution_flow.png)

**Image location in the repository:** `docs/images/build_1_2_tool_execution_flow.png`  
**This document's intended location:** `docs/learning/README.md`

### 3.2 Editable Mermaid flowchart

The same process is represented below in Mermaid so the diagram can be edited as the implementation evolves.

```mermaid
flowchart TD
    U[User objective] --> A[Aegis agent builds conversation and obtains tool definitions]
    A --> M[Model request: messages + tools + tool_choice auto]
    M --> D{Does the assistant message contain tool_calls?}

    D -->|No| F[Use assistant content as final answer]
    F --> R[Return AgentResult]

    D -->|Yes| C[Agent validates call objects, IDs, duplicates, and execution limits]
    C --> V{Are call structure and IDs valid, and are limits respected?}
    V -->|No| X[Abort agent run with RuntimeError]
    V -->|Yes| T[Tool runtime receives proposed call]

    T --> K{Is the requested tool registered?}
    K -->|No| E1[Create structured unknown-tool error]
    K -->|Yes| P[Parse JSON arguments]

    P --> J{Is JSON valid and an object?}
    J -->|No| E2[Create structured argument JSON error]
    J -->|Yes| S[Validate required fields, types, and extra fields]

    S --> Q{Do arguments satisfy the schema?}
    Q -->|No| E3[Create structured schema-validation error]
    Q -->|Yes| H[Invoke registered handler]

    H --> O{Did handler complete successfully?}
    O -->|Yes| OK[Create structured success result]
    O -->|No| E4[Create controlled execution error]

    E1 --> APP[Append assistant tool-call message and tool result]
    E2 --> APP
    E3 --> APP
    E4 --> APP
    OK --> APP

    APP --> CONT[Send conversation to model again]
    CONT --> M
```

### 3.3 The request/response sequence

There are normally at least two model requests in a successful tool interaction: one to request the tool and another to continue after receiving its result.

```mermaid
sequenceDiagram
    participant U as User
    participant A as Aegis Agent
    participant M as DeepSeek Model
    participant R as Tool Runtime
    participant C as Calculator

    U->>A: Calculate (125 * 48) + 12
    A->>M: Objective + calculator definition
    M-->>A: Assistant message with tool_calls
    Note over A: Validate call structure, IDs, and limits
    A->>R: Execute proposed tool call
    R->>R: Check registry and validate JSON arguments
    R->>C: calculator(expression)
    C-->>R: 6012
    R-->>A: Structured execution result
    A->>M: Original assistant tool call + tool result
    M-->>A: Final natural-language answer
    A-->>U: AgentResult
```

### 3.4 Stage A — Provide tool definitions

The model needs to know which tools are available and how to request them. Aegis sends a tool definition as part of the Chat Completions request.

A simplified calculator definition looks like this:

```json
{
  "type": "function",
  "function": {
    "name": "calculator",
    "description": "Evaluate a basic arithmetic expression.",
    "parameters": {
      "type": "object",
      "properties": {
        "expression": {
          "type": "string",
          "description": "Arithmetic expression to evaluate."
        }
      },
      "required": ["expression"],
      "additionalProperties": false
    }
  }
}
```

This definition contains:

- **Name:** the tool's identity (`calculator`).
- **Description:** what the tool does.
- **Parameters:** the expected input structure.
- **Types:** the expected type of each argument.
- **Required fields:** arguments that must be supplied.

This is a contract between Aegis and the model. It tells the model how to request the tool. It does not give the model direct access to the Python function.

### 3.5 Stage B — Receive the model's proposal

A model response can contain a `tool_calls` array instead of a final text answer. The live smoke test returned a structure equivalent to:

```json
{
  "role": "assistant",
  "content": null,
  "tool_calls": [
    {
      "id": "call_example",
      "type": "function",
      "function": {
        "name": "calculator",
        "arguments": "{\"expression\": \"(125 * 48) + 12\"}"
      }
    }
  ]
}
```

Important fields:

| Field | Meaning |
|---|---|
| `role` | The message was generated by the assistant/model |
| `content` | Often `null` when the model is requesting a tool rather than returning final text |
| `tool_calls` | The requested tool operations |
| `id` | Identifier for this individual tool call |
| `type` | The kind of tool call; this implementation accepts `function` |
| `function.name` | The registered function name being requested |
| `function.arguments` | JSON-encoded argument text |

A subtle but important detail: `arguments` is a JSON string inside the response. It is not automatically a Python dictionary. Aegis must decode and validate it before dispatching the handler.

### 3.6 Stage C — Execute and return the result

After validation, the calculator returns `6012`. The runtime serializes that value into a structured result and the agent appends a tool message to the conversation.

Example:

```json
{
  "role": "tool",
  "tool_call_id": "call_example",
  "content": "{\"ok\": true, \"result\": 6012}"
}
```

The `tool_call_id` is essential. It associates the result with the original tool request. This becomes particularly important when a model requests multiple tools in one response.

### 3.7 Stage D — Ask the model to continue

The conversation sent back to the model contains:

1. The system instructions.
2. The user's objective.
3. The assistant's original tool-call message.
4. The tool's execution result.

The model can now use the result to produce its final answer. It may also request another tool, in which case the agent can continue another bounded round.

The calculator does not communicate directly with DeepSeek. Aegis is the intermediary.

---

## 4. What happens when a tool call fails

A model-generated tool request is untrusted input. The model may invent a tool name, generate malformed JSON, omit a required argument, use the wrong type, or request an operation that fails. Aegis must validate requests in its own application code rather than assuming the model will always follow the schema.

### 4.1 Failure behaviour

| Failure or condition | Runtime/agent behaviour | Does the handler execute? | Can the model receive a result? |
|---|---|---:|---:|
| No tool call was requested | Agent treats assistant content as final response | No | Not applicable; run completes |
| Unknown tool name | Runtime returns a structured `Unknown tool` error | No | Yes, as a tool message |
| Malformed JSON arguments | Runtime returns a structured JSON error | No | Yes, as a tool message |
| Arguments decode to a non-object | Runtime returns an argument-object error | No | Yes, as a tool message |
| Missing required argument | Runtime returns a validation error | No | Yes, as a tool message |
| Unexpected argument with `additionalProperties: false` | Runtime returns a validation error | No | Yes, as a tool message |
| Argument has the wrong supported type | Runtime returns a validation error | No | Yes, as a tool message |
| Calculator raises an expected `ValueError` | Runtime returns the error message in a controlled result | The handler was invoked | Yes, as a tool message |
| Handler raises an unexpected exception | Runtime masks internals and returns a generic failure | The handler was invoked | Yes, as a tool message |
| Missing/invalid tool-call ID | Runtime raises `ToolRuntimeError`; the agent run stops | No | No normal tool-result continuation |
| Malformed tool-call object or duplicate call ID in a round | Agent rejects the response and raises `RuntimeError` | No calls in that round are executed | No normal tool-result continuation |
| Maximum tool rounds exceeded | Agent raises `RuntimeError` | No additional round is executed | No normal continuation |
| Maximum calls in a round exceeded | Agent raises `RuntimeError` | No calls in that round are executed | No normal continuation |

### 4.2 Unknown tool example

Suppose the model requests:

```json
{
  "id": "call_unknown_1",
  "type": "function",
  "function": {
    "name": "delete_everything",
    "arguments": "{}"
  }
}
```

Aegis looks up `delete_everything` in the registry. If it is not registered, the runtime does not search for a similarly named Python function and does not execute arbitrary code.

It returns a structured failure result, conceptually:

```json
{
  "ok": false,
  "error": "Unknown tool: delete_everything"
}
```

The agent associates that result with `call_unknown_1`, appends it as a tool message, and can ask the model to continue. The model may then explain that the requested tool is unavailable or choose another available action.

### 4.3 Invalid arguments example

The calculator expects a string:

```json
{
  "expression": "2 + 2"
}
```

If the model instead supplies:

```json
{
  "expression": 42
}
```

the runtime rejects the call because the `expression` argument is not a string. The calculator handler is not invoked.

### 4.4 Why errors are returned to the model

An invalid tool request does not always mean the entire agent run must fail. For ordinary tool-level failures, returning a structured result lets the model interpret the error and respond accordingly.

There is an important distinction:

- **Recoverable tool-level errors** (unknown tool, bad JSON, invalid arguments, handler failure) are returned as tool messages.
- **Agent/protocol boundary errors** (missing call ID, duplicate IDs, malformed call structure, exceeded execution limits) currently abort the agent run with an exception.

This is a deliberate initial policy. More advanced retry, repair, approval, and recovery policies can be added later.

---

## 5. Understanding the implementation files

The implementation is split into components so that the model client, agent, registry, runtime, and calculator do not all need to know about one another's internals.

### 5.1 `backend/aegis/model_client.py` — Model communication

The existing TokenRouter model client was extended with `chat_completion()`.

The key difference is that the original `generate()` method returns only text, while a tool-enabled interaction must preserve the complete assistant message, including `tool_calls` and provider-specific fields.

The client now has two interfaces:

| Method | Purpose | Return value |
|---|---|---|
| `chat_completion()` | Tool-capable Chat Completions request | Complete assistant message dictionary |
| `generate()` | Backward-compatible text generation | Text string |

`generate()` delegates to `chat_completion()` and extracts the text. Existing Build 1.1 code can continue using the simpler method.

The custom `IPv4HTTPSConnection` and `IPv4HTTPSHandler` were preserved. They explicitly resolve IPv4 addresses and retain the networking behaviour previously validated with the user's TokenRouter connection. Build 1.2 did not replace this networking implementation.

The model client remains a minimal synchronous client. It does not yet implement streaming, connection pooling, multi-provider routing, sophisticated retries, usage accounting, or a full provider abstraction layer.

### 5.2 `backend/aegis/agent.py` — The control-flow component

The agent maintains:

- Its name.
- Its role.
- Its instructions.
- The injected model client.
- An optional injected tool runtime.
- Maximum tool-call rounds.
- Maximum tool calls per round.

Its `run()` method constructs the conversation and executes the bounded model/tool loop.

The agent depends on the `ChatModelClient` protocol rather than directly depending on the TokenRouter HTTP implementation. This keeps the agent independent of a particular provider's networking code.

### 5.3 `backend/aegis/tools/calculator.py` — The arithmetic capability

The calculator performs arithmetic using a restricted AST evaluator. It does not know about Aegis, TokenRouter, messages, or agents.

### 5.4 `backend/aegis/tools/registry.py` — The capability catalogue

The registry stores `ToolDefinition` objects under their names. It provides lookup and converts registered definitions into the function-tool schema sent to the model.

### 5.5 `backend/aegis/tools/runtime.py` — The execution boundary

The runtime receives a model-proposed tool call, looks up the registered tool, parses and validates its arguments, invokes the handler, and creates a correlated result message.

### 5.6 `backend/aegis/tools/builtins.py` — Initial built-in registration

`create_default_tool_registry()` creates the initial registry and registers the calculator.

The same definition is used to expose the tool to the model and to identify the handler during execution. This avoids maintaining two separate definitions that could drift apart.

### 5.7 `backend/run_tool_agent.py` — Build 1.2 demonstration

This entry point constructs the real TokenRouter client, creates the default tool registry and runtime, injects them into an `AegisAgent`, submits an arithmetic objective, and prints the final answer and tool execution metadata.

---

## 6. The calculator and Abstract Syntax Trees

The calculator is intentionally simple, but its implementation introduces an important security and language-processing concept.

### 6.1 Why not use `eval()`?

A tempting implementation would be:

```python
result = eval(expression)
```

That is unsuitable for untrusted model-generated input. Python's `eval()` evaluates Python expressions, not just arithmetic. Depending on the execution environment and available objects, arbitrary code can be executed.

Instead, the calculator parses the expression into an **Abstract Syntax Tree (AST)** and evaluates only explicitly permitted node types.

### 6.2 What is an AST?

An AST is a structured representation of an expression. For example:

```python
(125 * 48) + 12
```

can be represented conceptually as:

```mermaid
flowchart TD
    ADD[Addition: +]
    MUL[Multiplication: *]
    A[125]
    B[48]
    C[12]
    ADD --> MUL
    ADD --> C
    MUL --> A
    MUL --> B
```

The parser identifies the operation structure. Our evaluator then decides which operations are allowed and evaluates them recursively.

### 6.3 Supported operations

| Expression type | Operator/example | Supported |
|---|---|---:|
| Addition | `+` | Yes |
| Subtraction | `-` | Yes |
| Multiplication | `*` | Yes |
| Division | `/` | Yes |
| Floor division | `//` | Yes |
| Modulo | `%` | Yes |
| Integer exponentiation | `**` | Yes, with a limit |
| Unary positive/negative | `+x`, `-x` | Yes |
| Parentheses | `(2 + 3) * 4` | Yes |
| Function calls | `open(...)` | No |
| Variable access | `x + 5` | No |
| Comparisons | `1 < 2` | No |
| Lists or arbitrary object access | `[1, 2]`, `obj.attr` | No |

### 6.4 Calculator limits

| Limit | Value | Purpose |
|---|---:|---|
| Maximum expression length | 256 characters | Reject excessive input length |
| Maximum AST nodes | 64 | Limit expression complexity |
| Maximum AST depth | 16 | Restrict deeply nested expressions |
| Maximum exponent magnitude | 12 | Restrict excessive exponentiation |
| Maximum numeric magnitude | `1e100` | Reject unreasonably large results |

This technique is a **restricted interpreter**: rather than executing arbitrary source code, it interprets a small permitted arithmetic language.

> **Security boundary:** The AST restrictions make this calculator appropriate for its current arithmetic purpose. They do not constitute a general-purpose sandbox for running arbitrary third-party code. Future executable tools will need stronger isolation and permission controls.

---

## 7. The tool registry

The registry answers one question:

**Which tools are available to this agent?**

### 7.1 Tool definitions

A `ToolDefinition` contains four main pieces of information:

| Field | Purpose |
|---|---|
| `name` | Tool identity, such as `calculator` |
| `description` | Human/model-readable explanation of its purpose |
| `parameters` | Input schema describing accepted arguments |
| `handler` | The actual Python callable that performs the operation |

For the calculator, the handler points to:

```python
handler=calculator
```

The registry stores definitions in a dictionary, conceptually:

```text
calculator -> ToolDefinition
```

When the runtime receives a request for `calculator`, it looks up that name in the registry.

### 7.2 Allowlisting

The registry implements an initial **allowlist** approach: only explicitly registered tools can be invoked through the runtime.

A model request for a name that is not registered is rejected. The runtime does not import arbitrary modules or discover arbitrary functions based on model-generated names.

### 7.3 Why the registry matters

As the platform grows, we may register tools such as:

```text
calculator
web_search
file_reader
file_writer
database_query
code_executor
```

We do not want to write separate model-integration logic for every tool. Instead, the registry provides definitions to the model and gives the runtime a trusted mapping to the corresponding handler.

Future agents may receive different registries or capability sets. For example:

| Future agent | Possible tools |
|---|---|
| Research agent | `web_search`, `file_reader` |
| Calculation agent | `calculator` |
| Coding agent | `file_reader`, `code_executor` |
| Documentation agent | `file_reader`, `file_writer` |

These are illustrative future capabilities, not tools implemented in Build 1.2. Per-agent permission enforcement is also not yet implemented.

---

## 8. The tool runtime and execution boundary

The registry tells Aegis which tools exist. The runtime determines whether a particular request can be executed.

### 8.1 Runtime validation sequence

1. Check that the tool call is an object.
2. Check that it has a valid call ID.
3. Check that the call type is `function`.
4. Extract and validate the function name.
5. Look up the name in the registry.
6. Decode the JSON-encoded arguments.
7. Confirm the decoded arguments are an object.
8. Validate required arguments and supported types.
9. Reject unexpected arguments when the schema prohibits them.
10. Invoke the registered handler.
11. Serialize the success or failure result.

### 8.2 Why the runtime returns structured errors

Suppose the calculator receives:

```text
10 / 0
```

The calculator raises an arithmetic error. The runtime turns the expected error into a structured failure result rather than automatically crashing the entire agent.

The model can receive the failure as a tool message and explain the problem or choose another action.

Unexpected handler exceptions are masked with a generic internal-error message so internal implementation details are not exposed to the model.

### 8.3 Correlation IDs

Each proposed tool call has an ID. The runtime preserves it in the corresponding result message.

This is a distributed-systems concept called **correlation**: a response must be associated with the request that produced it.

It is particularly important when a model requests multiple tools in one assistant message. The result for each tool call must carry the matching `tool_call_id`.

### 8.4 The runtime is not a security sandbox

The current runtime validates the model's request and controls dispatch to registered handlers. It does not isolate a handler's operating-system permissions.

It does not yet provide:

- Process or container isolation.
- Per-tool filesystem restrictions.
- Network egress restrictions.
- Tool execution timeouts.
- Memory or CPU limits.
- Human approval for sensitive operations.
- Comprehensive permission policies.

A registered handler is trusted application code. Adding a powerful handler in the future will require an appropriate security design, not just a schema definition.

---

## 9. The agent execution loop

This is the central change in `agent.py`.

### 9.1 From one request to repeated interaction

Build 1.1 made one model request and returned the text. Build 1.2 performs repeated requests while the model asks for tools and stops when a final text response arrives.

Conceptually:

```python
while True:
    assistant_message = model_client.chat_completion(...)
    tool_calls = assistant_message.get("tool_calls") or []

    if not tool_calls:
        return final_response

    for tool_call in tool_calls:
        execution_result = tool_runtime.execute(tool_call)
        messages.append(execution_result.to_message())
```

This is a primitive **agent execution loop**. The model proposes the next operation; the agent controls whether that operation can be executed and whether another model request is made.

### 9.2 Why the agent uses a tool runtime

The agent does not directly call:

```python
calculator(expression)
```

It delegates through:

```python
self.tool_runtime.execute(tool_call)
```

The agent does not need to know the implementation details of every tool. It only needs to know that the injected runtime accepts tool-call requests.

This is an example of **separation of concerns** and **dependency injection**.

### 9.3 Dependency injection

The runtime and model client are supplied when the agent is constructed:

```python
researcher = AegisAgent(
    name="AegisResearcher",
    role="Technical assistant.",
    instructions="Use tools appropriately.",
    model_client=model_client,
    tool_runtime=tool_runtime,
)
```

The agent does not create its own TokenRouter client or calculator internally. This makes the implementation easier to test and allows components to be replaced without rewriting the agent.

### 9.4 Why preserve the complete assistant message?

The tested DeepSeek response included a provider-specific field named `reasoning_content`.

The agent preserves the complete assistant message in the conversation history rather than reconstructing only `role` and `content`:

```python
messages.append(dict(assistant_message))
```

Provider-specific fields may be required for a valid continuation, especially with reasoning-oriented models. Aegis does not need to interpret every such field, but the integration layer should preserve the fields required by the provider's protocol.

Different providers may have different continuation requirements. Those differences belong at the model integration boundary rather than being hard-coded throughout the tool runtime.

### 9.5 Why limit tool calls?

The agent uses these default limits:

```python
max_tool_rounds = 5
max_tool_calls_per_round = 8
```

Without limits, a model could keep requesting tools indefinitely, potentially consuming API credits or repeatedly invoking operations.

The current limits imply a theoretical maximum of 40 tool executions in a run if all five permitted rounds each contain eight calls.

These are basic execution bounds, not a complete resource-governance system.

### 9.6 Why execute tools sequentially?

The current implementation uses a normal loop:

```python
for tool_call in tool_calls:
    execution_result = self.tool_runtime.execute(tool_call)
```

If a model requests three tools in one response, Aegis executes them one at a time.

Parallel execution is intentionally deferred because it introduces additional concepts:

- Concurrency and task scheduling.
- Synchronization.
- Shared-state protection.
- Failure aggregation.
- Execution ordering and dependencies.
- Cancellation and timeout behaviour.

Those concepts deserve a separate learning milestone rather than being mixed into the first tool-enabled agent.

### 9.7 Conversation state is still temporary

The agent constructs its `messages` list inside `run()`. The list exists for that execution and is not saved as durable conversation history.

Build 1.2 therefore supports continuation within a single run, but it does not implement persistent memory, long-term conversation history, or recovery after a process restart.

---

## 10. Why the original example was preserved

Aegis is a learning-first project. Example programs should preserve how each milestone was demonstrated rather than being overwritten whenever the underlying engine gains a feature.

The project keeps separate entry points while sharing the evolving implementation:

| Entry point | Milestone | Demonstration |
|---|---|---|
| `backend/run_agent.py` | Build 1.1 | Basic single-agent model interaction |
| `backend/run_tool_agent.py` | Build 1.2 | Agent that can request and execute a calculator tool |

Both programs use the same evolving `AegisAgent` class. They differ in how the agent is configured and what capability they demonstrate.

This preserves historical demonstrations without duplicating the agent implementation.

The same discipline should be followed in future milestones: preserve earlier examples, tests, and learning notes unless there is a deliberate reason to change or retire them.

---

## 11. Testing strategy and verified result

We used three levels of testing. Passing one level does not prove the entire system works; each level verifies a different boundary.

### 11.1 Calculator unit tests

These test arithmetic independently from the model and agent. They cover valid operations, expression precedence, invalid syntax, division by zero, limits, and rejection of unsupported Python expressions.

### 11.2 Registry, runtime, and agent tests

The agent tests use a `FakeModelClient` that returns predetermined responses rather than calling TokenRouter.

This makes control-flow tests repeatable, fast, and inexpensive. The fake client simulates normal text responses, tool requests, unknown tools, execution failures, and execution-limit violations.

This is an example of a **test double**: a substitute for a real dependency used during testing.

### 11.3 Live integration test

The final demonstration used the actual configured TokenRouter endpoint and DeepSeek model.

The live run verified that the model could request the tool, Aegis could execute it, and the model could use the returned result to formulate the final response.

### 11.4 Test results

The completed test suite contains 32 tests:

| Test group | Tests |
|---|---:|
| Calculator | 13 |
| Registry and tool runtime | 13 |
| Agent execution loop | 6 |
| **Total** | **32** |

The user ran the complete suite and confirmed that all tests passed.

Run the suite again with:

```bash
python -m unittest discover -s backend/tests -v
```

### 11.5 Verified live execution

The successful demonstration produced:

```text
AGENT: AegisResearcher
PROVIDER: TokenRouter
MODEL: deepseek/deepseek-v4.1-flash-1017-free
TOOL ROUNDS: 1
TOOL CALLS HANDLED: 1

OBJECTIVE:
Calculate (125 * 48) + 12 using the calculator.
Show the expression and explain the result.

AGENT RESPONSE:
Expression: (125 * 48) + 12
Result: 6012

Explanation:
- First, the multiplication inside the parentheses: 125 × 48 = 6000
- Then add 12: 6000 + 12 = 6012
```

The model correctly explained the arithmetic:

\[
125 \times 48 = 6000
\]

\[
6000 + 12 = 6012
\]

**Verified outcome:** one tool round, one tool call handled, calculator result `6012`, and a successful final model response.

---

## 12. Engineering concepts learned

Build 1.2 introduced several software-engineering concepts that will recur throughout Aegis.

| Concept | Where it was used | Why it matters |
|---|---|---|
| Separation of concerns | Calculator, registry, runtime, agent | Each component has a distinct responsibility |
| Dependency injection | Model client and runtime supplied to the agent | Components can be replaced and tested independently |
| Abstraction | `ChatModelClient` protocol | Agent does not depend on a particular HTTP implementation |
| Interface/schema contract | Tool definitions | Model requests have a defined structure |
| Allowlisting | Tool registry | Only registered tools can execute through the runtime |
| Input validation | Tool runtime | Untrusted model output is checked before execution |
| Dispatching | Registry and runtime | Requests are routed to the correct handler |
| Execution loop | Agent | Enables repeated model/tool interaction |
| Correlation IDs | `tool_call_id` | Associates results with their original requests |
| Fault handling | Structured tool errors | Recoverable tool failures need not crash the agent |
| Resource limits | Maximum tool rounds and calls | Controls potentially unbounded execution |
| Test doubles | `FakeModelClient` | Tests stay deterministic without API calls |
| Restricted interpretation | Python AST calculator | Only explicitly supported operations are evaluated |

### Two concepts to remember especially well

**Dependency injection:** We can provide an agent with a different model client or tool runtime without rewriting its internal logic. This becomes valuable when we introduce different agent types and providers.

**Correlation IDs:** They may seem like a minor API detail now, but in multi-agent and asynchronous systems, correctly matching a response to its originating request is essential.

---

## 13. Current capabilities and limitations

Build 1.2 is a working first tool-enabled agent, not a complete production tool platform.

### Implemented

- Single-agent model interaction.
- TokenRouter Chat Completions integration.
- Complete assistant-message handling for tool calls.
- Tool definitions and parameter schemas.
- Tool registry and allowlisted lookup.
- Calculator with restricted AST evaluation.
- Argument parsing and validation.
- Controlled tool dispatch.
- Correlated tool-result messages.
- Bounded agent execution loop.
- Sequential tool-call execution.
- Structured agent result metadata.
- Independent unit tests and a live integration demonstration.

### Not implemented yet

- Per-agent capability permissions.
- Human approval policies.
- Process or container sandboxing.
- Full JSON Schema support.
- Tool timeouts and retry policies.
- Parallel tool execution.
- Durable conversation state.
- Persistent agent memory.
- Model/tool usage accounting.
- Multi-agent delegation.
- Workflow orchestration.
- Crash recovery and durable task execution.

### Important security distinction

The runtime validates model-generated requests and restricts invocation to registered handlers. It does not isolate the handler's operating-system permissions. A future `file_writer` or `code_executor` tool will require a much stronger permission and isolation design than the current calculator.

---

## 14. Architecture decisions

The following decisions were made for this milestone:

1. **Build Aegis's own orchestration architecture.** LangChain and LangGraph may be studied for ideas, but they are not the core orchestration engine in the current plan.
2. **Keep model communication separate from tool execution.** The model client transports messages; the runtime invokes registered tools.
3. **Use a registry as the source of tool definitions.** The model-facing schema and execution handler come from the same registered definition.
4. **Preserve complete assistant messages.** Provider-specific continuation fields, such as `reasoning_content` in the tested response, are retained.
5. **Validate every tool request.** Model output is treated as untrusted input.
6. **Keep tools independently testable.** The calculator has no dependency on the model or agent.
7. **Execute sequentially for now.** Concurrency is deferred to a later learning milestone.
8. **Preserve milestone demonstrations.** Build 1.1's entry point remains; Build 1.2 has its own entry point.
9. **Commit after each milestone.** Tests, runnable examples, and learning documentation should be completed before the milestone commit.

### Framework decision: LangChain and LangGraph

The current plan is to build Aegis's orchestration engine ourselves rather than use LangChain or LangGraph as its core.

We can study their abstractions and design patterns, but Aegis will own the agent execution, coordination, task scheduling, workflow and tool-runtime architecture. Established supporting libraries can still be used where appropriate; the decision is not to reinvent every supporting utility.

---

## 15. Repository structure

The relevant project structure after Build 1.2 is:

```text
D:\Aegis
│
├── backend
│   ├── aegis
│   │   ├── __init__.py
│   │   ├── agent.py
│   │   ├── model_client.py
│   │   └── tools
│   │       ├── __init__.py
│   │       ├── calculator.py
│   │       ├── registry.py
│   │       ├── runtime.py
│   │       └── builtins.py
│   │
│   ├── experiments
│   │   ├── tokenrouter_smoke_test.py
│   │   └── tool_calling_smoke_test.py
│   │
│   ├── tests
│   │   ├── test_calculator.py
│   │   ├── test_tool_runtime.py
│   │   └── test_agent.py
│   │
│   ├── run_agent.py
│   └── run_tool_agent.py
│
└── docs
    ├── images
    │   └── build_1_2_tool_execution_flow.png
    └── learning
        └── README.md
```

The documentation image is referenced using a relative Markdown path:

```markdown
![Aegis Build 1.2 tool execution flow](../images/build_1_2_tool_execution_flow.png)
```

Keeping the image in `docs/images/` lets multiple learning documents reuse it without duplicating the image file.

---

## 16. Milestone verification and commit

Aegis follows a learning-first, implementation-led development process. Each milestone should finish with:

1. Implementation.
2. Tests.
3. A runnable demonstration.
4. A detailed learning record explaining what was built and why.
5. A Git commit.

For Build 1.2, the test suite was run and all 32 tests passed. The live TokenRouter demonstration also completed successfully.

Useful verification commands:

```bash
python -m unittest discover -s backend/tests -v
python backend/run_tool_agent.py
```

Check the repository state:

```bash
git status --short
```

The agreed milestone commit message is:

```bash
git add .
git commit -m "feat(agent): implement controlled tool execution loop"
```

Keep `.env` excluded from version control. It contains the real API key and must not be committed. The `.env.example` template is safe to keep in the repository as long as it contains no secret values.

---

## 17. What comes next

The next planned learning stage is **Build 2 — Multiple Specialized Agents**.

Build 1.2 gave one agent the ability to use a tool. Build 2 will explore how multiple agents with different roles, instructions, and capabilities can work together.

Possible specialized agents include:

| Agent | Possible responsibility |
|---|---|
| Research agent | Research and analysis |
| Calculation agent | Arithmetic and numerical tasks |
| Coding agent | Code analysis and development |
| Writing agent | Documentation and synthesis |

A later coordination layer can assign work and manage interactions. The formal orchestrator is a subsequent roadmap milestone; the conceptual coordinator below is not implemented in Build 1.2.

```mermaid
flowchart TD
    O[Shared objective / experiment harness] --> R[Research agent]
    O --> C[Calculation agent]
    O --> D[Coding agent]
    O --> W[Writing agent]

    R --> OUT[Combined observations and outputs]
    C --> OUT
    D --> OUT
    W --> OUT

    FUTURE[Future orchestrator: assign tasks, coordinate, track state] -. later milestone .-> O
```

The Build 2 learning goals include:

- Creating multiple specialized agents.
- Understanding how role and instructions change agent behaviour.
- Passing tasks and results between agents.
- Exploring delegation and collaboration.
- Understanding shared context and message boundaries.
- Identifying when a coordinator/orchestrator is needed.

The goal is not to introduce a large orchestration platform all at once. We will build small experiments, understand their behaviour, test their limitations, and progressively evolve the architecture.

---

## 18. Key takeaways

Build 1.2 introduced the difference between a simple LLM request and an agent that can perform actions through tools.

The central lessons are:

1. **A model is not an agent.** The agent controls the execution loop.
2. **A tool definition is not a tool execution.** The definition tells the model how to request a capability; the runtime validates and invokes the handler.
3. **Tool calling is not unrestricted autonomy.** Aegis remains responsible for what can execute.
4. **Model output is untrusted input.** Tool names, call IDs, JSON arguments, types, and execution limits must be validated.
5. **The tool result is part of the conversation.** Aegis sends it back using the original tool-call ID so the model can continue.
6. **Separate components are easier to test and evolve.** The calculator, registry, runtime, model client, and agent have distinct responsibilities.
7. **Preserve learning milestones.** Keep earlier demonstrations and record why the architecture changes.

This is the foundation for more advanced Aegis capabilities, including multi-agent collaboration, delegation, orchestration, parallel execution, persistent memory, and durable workflows.
