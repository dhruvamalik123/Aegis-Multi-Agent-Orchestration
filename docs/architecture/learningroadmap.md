# Aegis roadmap — governing development plan

| Stage | Milestone | Main learning objectives |
| --- | --- | --- |
| Build 1.1 | First AI agent | Model integration, agent identity, instructions and execution |
| Build 1.2 | Tool-enabled agent | Tool calling, registry, validation and execution runtime |
| Build 2 | Multiple specialized agents | Collaboration, delegation, communication and shared context |
| Build 3 | Custom orchestrator | Objective decomposition, task assignment and coordination |
| Build 4 | Parallel execution | Concurrency, synchronization, scheduling and failure handling |
| Build 5 | Model gateway | Local/cloud providers, model routing and usage tracking |
| Build 6 | Advanced tools and capabilities | Permissions, sandboxing, approvals and security |
| Build 7 | Workflows and persistence | DAGs, PostgreSQL, durable tasks, retries and recovery |
| Build 8 | Memory and context | Working, project and agent memory, artifacts and provenance |
| MCP phase | MCP client and server | Learn MCP, consume external MCP servers and build our own server |
| Build 9 | Dashboard and observability | API, visual interface, events and monitoring |
| Build 10 | Reusable platform | Refactoring, modularity, versioning, extensibility and reliability |

## Two governing principles remain unchanged

- We build our own orchestration engine; LangChain and LangGraph are learning references, not core dependencies.
- We learn by implementing, testing, examining failures and documenting decisions. We commit after every completed milestone.