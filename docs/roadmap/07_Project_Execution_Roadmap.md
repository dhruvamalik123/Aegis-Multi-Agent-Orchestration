# Aegis — Project Execution Roadmap
*A step-by-step path from architecture documents to a working multi-agent orchestration platform*
*Version 1.0 | 13 December 2026*

> **Use this as the controlling execution sequence.** The architecture specifications are references; this roadmap tells you what to do, in what order, and when to move on.

## 1. How to use this roadmap
### The controlling rule
Use this roadmap as the project’s execution sequence. The seven architecture documents are reference specifications, not seven separate projects and not a checklist to implement all at once. Work phase by phase; do not move to the next phase until the exit criteria for the current phase are met.

### One active milestone
At any point, keep one milestone in progress, one next milestone queued, and the remaining work in the backlog. Avoid parallel implementation across unrelated subsystems until the shared contracts and persistence model are stable.

### How to consult the documents
Read only the sections relevant to the current phase. If an implementation decision conflicts with a specification, record the discrepancy, resolve it, and update the specification before coding around it.

## 2. The project path at a glance
### Phase 0 — Establish the project workspace
Create the repository, development environment, decision log, issue/milestone board, and a clean local run workflow.

### Phase 1 — Review and close architecture decisions
Review scope, boundaries, operational assumptions, and the small set of unresolved engineering decisions. Do not start feature implementation yet.

### Phase 2 — Freeze the v1 architecture baseline
Reconcile requirements, component design, database, API, execution protocol, and security specifications. Mark the baseline approved and versioned.

### Phase 3 — Build the application skeleton
Create the modular-monolith codebase, configuration system, dependency wiring, health endpoints, structured logging, and test setup.

### Phase 4 — Establish persistence and event foundations
Implement PostgreSQL migrations, core records, durable event history, transactional outbox/inbox, idempotency, and repository patterns.

### Phase 5 — Implement the durable task and worker lifecycle
Implement task claiming, leases, heartbeats, attempts, cancellation, retry rules, recovery, and worker process management.

### Phase 6 — Implement workflow execution
Implement immutable workflow revisions, DAG validation, dependency scheduling, execution state, and end-to-end workflow progress.

### Phase 7 — Implement agent definitions and controlled provisioning
Implement agent registry, immutable versions, instance lifecycle, proposals, validation, policy checks, and controlled activation.

### Phase 8 — Implement the model gateway
Normalize local and cloud model providers behind one interface; add capability metadata, routing, timeouts, usage tracking, and provider failure handling.

### Phase 9 — Implement tools and policy enforcement
Add the tool registry/runtime, schema validation, per-call authorization, sandboxing, budgets, approvals, and audit records.

### Phase 10 — Implement context, memory, and artifacts
Add bounded context assembly, explicit memory storage/retrieval, artifact metadata/storage, provenance, and access controls.

### Phase 11 — Deliver the API and dashboard
Expose the stable versioned API and build the visual dashboard for projects, workflows, agents, tasks, approvals, logs, and execution monitoring.

### Phase 12 — Reliability, observability, and operational controls
Add traces, metrics, dashboards, backup/restore procedures, retention, resource limits, and failure-recovery validation.

### Phase 13 — End-to-end acceptance and release
Run realistic scenarios, security tests, crash/restart tests, documentation checks, and a release-readiness review.

## 3. Detailed phase plan and exit gates
### Phase 0 — Establish the project workspace
Read: Document 00 only for the document map and readiness process. Create a Git repository with main/development branch policy, Python backend and frontend workspace, .env.example, configuration validation, formatting/linting, pytest, frontend tests, and a decision log. Keep secrets and runtime data out of Git. Exit gate: a fresh checkout can install dependencies, run tests, start the empty backend and frontend, and report health.

### Phase 1 — Review and close architecture decisions
Read in this order: 01 Requirements; 02 Component Design; 05 Agent and Execution Protocol; 06 Security and Reliability; then 03 Database and 04 API. Confirm v1 scope, trust boundaries, lifecycle semantics, task states, retry policy, local authentication, PostgreSQL queue claiming, artifact storage strategy, memory retrieval approach, event retention, provider capability normalization, and Windows/WSL2 sandbox constraints. Exit gate: each open decision has an owner, chosen option, rationale, and recorded consequence; unresolved decisions are explicitly deferred rather than silently assumed.

### Phase 2 — Freeze the v1 architecture baseline
Run a consistency review across all documents. Check that every requirement maps to a component and test; every persisted entity has an owner; API payloads match domain contracts; state transitions agree across task, workflow, and agent protocols; and security controls are assigned to enforcement points. Update the documents and create ADRs for material decisions. Exit gate: Architecture Baseline v1.0 is approved, internally consistent, and tagged in version control.

### Phase 3 — Build the application skeleton
Implement the backend package structure, API process, orchestrator process, worker entry point, shared configuration, dependency injection/composition root, structured logs, exception handling, health/readiness endpoints, and test fixtures. Create the React/TypeScript app shell but do not build the full dashboard yet. Exit gate: API, orchestrator, and worker can start independently against the same validated configuration; automated smoke tests pass.

### Phase 4 — Establish persistence and event foundations
Implement PostgreSQL connection management, SQLAlchemy models, Alembic migrations, transaction boundaries, repositories, UUID/UTC conventions, JSONB validation boundaries, event records, transactional outbox, inbox deduplication, and idempotency keys. Start with projects, executions, events, outbox/inbox, workers, tasks, and attempts; add later-domain tables when their phase begins. Exit gate: migrations apply from an empty database; event publication survives process restart; duplicate messages are safely deduplicated; tests verify transaction rollback and idempotent requests.

### Phase 5 — Implement durable task and worker lifecycle
Implement task creation, claim/lease using PostgreSQL concurrency-safe transactions, lease renewal, heartbeat, attempt records, timeout, cancellation, retry/backoff, dead-letter state, worker shutdown, and stale-lease recovery. Use deterministic test workers before connecting real models. Exit gate: multiple workers cannot own the same active lease; killed workers’ tasks recover; retry and cancellation state transitions are tested; no task disappears silently.

### Phase 6 — Implement workflow execution
Implement workflow definitions and immutable revisions, DAG parser/validator, cycle detection, dependency rules, run creation, node scheduling, result propagation, and run-level cancellation/failure policies. Keep workflow execution independent of LLM behavior. Exit gate: a multi-step DAG with branches, joins, failed dependencies, retries, and cancellation runs correctly using deterministic task handlers.

### Phase 7 — Implement agent registry and controlled provisioning
Implement agent definitions, immutable versions, capability declarations, input/output schemas, budgets, tool grants, validation, proposal review, policy checks, publish/retire lifecycle, and runtime instances. Dynamic creation must create a proposal or candidate version; it must not self-publish, grant permissions, or change platform policy. Exit gate: an agent can be proposed, validated, approved where required, versioned, instantiated, assigned, and retired with a complete audit trail.

### Phase 8 — Implement the model gateway
Define a provider-neutral request/response contract and capability model. Implement one local provider adapter first, then one cloud adapter, with explicit timeouts, retries, cancellation, token/usage accounting where available, model profiles, routing policy, and secret references. Keep provider-specific fields inside adapters. Exit gate: the same agent task can run against at least two provider types without changing orchestration code; provider errors and usage are recorded.

### Phase 9 — Implement tools and policy enforcement
Create a typed tool registry and adapter contract. Enforce authorization on every invocation, validate arguments and results, apply timeout/output/resource limits, isolate risky execution, redact secrets, and record audit events. Add approval-required actions with approval bound to exact parameters/hash and expiry. Exit gate: denied, malformed, expired, replayed, over-budget, and approval-required tool calls behave as specified; a tool cannot expand its own permissions.

### Phase 10 — Implement context, memory, and artifacts
Implement context assembly with explicit size budgets and provenance; separate task context from persistent memory; add memory scopes, retrieval filters, retention/deletion behavior, and artifact metadata with atomic writes and integrity hashes. Begin with local filesystem artifact storage behind an interface. Exit gate: an execution can create, reference, retrieve, and permission-check artifacts; memory retrieval is scoped and testable; missing/corrupt artifacts are detected.

### Phase 11 — Deliver the API and dashboard
Complete the REST API from Document 04, request/response validation, pagination, error envelope, authentication, idempotency, and WebSocket notifications. Build dashboard views in this order: project/execution list; execution detail and DAG; task/agent detail; logs/events; approvals; provider and system status. Use REST history as the source of truth and WebSocket only for notification/live updates. Exit gate: a user can submit, inspect, cancel, and troubleshoot an execution from the UI; reconnecting restores state from API history.

### Phase 12 — Reliability, observability, and operations
Instrument API, orchestration, worker, model, and tool boundaries with trace IDs, metrics, and structured logs. Add OpenTelemetry export, Prometheus/Grafana where useful, resource budgets, concurrency controls, retention jobs, backup/restore, and operational runbooks. Validate local GPU/provider telemetry without making it a control-plane dependency. Exit gate: failures are diagnosable from execution/task IDs; backup restore is demonstrated; resource limits and retention are exercised.

### Phase 13 — End-to-end acceptance and release
Run acceptance scenarios: deterministic DAG; agent-to-agent delegation; local model execution; cloud model execution; tool call denied by policy; approval-gated side effect; provider outage; worker crash/recovery; API restart; database restart; cancellation; duplicate event delivery; and artifact retrieval. Run security, migration, load/concurrency, and UI smoke tests. Exit gate: all P0 requirements pass, no unresolved critical/high security defects remain, recovery objectives are documented, and release notes plus operator/user documentation are complete.

## 4. First implementation milestone: the durable foundation
### Do not start with autonomous agents
The first milestone should prove that Aegis can accept work, persist it, schedule it, execute a deterministic handler, record events, and recover after a worker restart. This validates the control plane before model unpredictability is introduced.

### Milestone deliverables
Repository and local setup; configuration and secret handling; PostgreSQL migrations; project/execution/task/attempt/event/outbox/inbox/worker persistence; API endpoint to submit and inspect a simple execution; orchestrator scheduler; worker lease/heartbeat; deterministic test handler; event history; basic tests; developer setup guide.

### Milestone acceptance scenario
Submit a simple two-task workflow through the API. Confirm both tasks and events are persisted. Stop the worker while a task is leased. Restart the worker. Confirm the stale lease is recovered, the task is retried according to policy, the workflow reaches a terminal state, and the event history explains every transition.

### Explicitly out of scope for this milestone
LLM planning, dynamic agent generation, multi-agent collaboration, vector databases, advanced memory, complex tool execution, full dashboard, Kubernetes, Kafka, Redis, and distributed deployment.

## 5. Recommended build order inside each phase
### Use vertical slices
For each capability, implement the domain contract/state machine first, then persistence, then service logic, then API or process integration, then tests and observability. Avoid creating large empty module structures that have no tested behavior.

### Test failure paths alongside happy paths
For every durable operation, test duplicate requests, invalid transitions, process interruption, timeout, cancellation, and recovery as applicable.

### Keep deterministic tests
Use fake model and tool adapters in orchestration tests. Reserve real local/cloud provider calls for integration tests so the core execution engine remains reproducible.

### Do not prematurely distribute
Start as a modular monolith with separately runnable API, orchestrator, and worker processes. Add infrastructure such as Redis, Kafka, Kubernetes, or a separate vector store only when a measured requirement justifies it.

## 6. Document reading map
### Document 00 — Register and readiness plan
Use at project kickoff, architecture reviews, and baseline approval. It tells you which documents exist and what must be resolved before implementation.

### Document 01 — System Requirements
Primary source for what Aegis must do and how acceptance is judged. Consult when defining milestones and tests.

### Document 02 — Component Design
Primary source for subsystem responsibilities, process boundaries, and dependency direction. Consult when creating packages and service interfaces.

### Document 03 — Database Design
Consult when implementing migrations, repositories, indexes, constraints, and transaction behavior. Do not create all future tables prematurely.

### Document 04 — API and Integration
Consult when implementing public endpoints, schemas, error handling, idempotency, and WebSocket behavior.

### Document 05 — Agent and Execution Protocol
Consult when implementing task assignment, agent lifecycle, workflow semantics, messages, leases, and result validation.

### Document 06 — Security and Reliability
Consult continuously, not only at the end. Every tool, permission, approval, secret, retry, and recovery feature must follow it.

## 7. Working rules and change control
### Keep a decision log
For every unresolved or changed architecture choice, record ID, date, context, options, decision, rationale, consequences, and affected documents.

### Trace requirements to tests
Each P0 requirement should map to one or more implementation components and automated acceptance tests. A feature is not complete merely because its endpoint or UI exists.

### Version contracts
Published agent versions, workflow revisions, API contracts, and event schemas must be versioned. Avoid silently changing persisted semantics.

### Protect the trust boundary
Models and agents propose; Aegis validates and authorizes. Never let model output directly mutate permissions, global policy, published definitions, or external systems.

### Review before expanding scope
Do not add multi-user support, distributed deployment, advanced memory infrastructure, or extra orchestration frameworks to v1 without a documented requirement and architecture review.

## 8. What to do next — the immediate sequence
- **Step 1:** Open Document 00 and this roadmap. Treat this roadmap as the work sequence and Document 00 as the document/readiness register.

- **Step 2:** Review Document 01 and mark every requirement as keep, change, defer, or remove for v1.

- **Step 3:** Review the open decisions listed in Document 00. Resolve the decisions that affect security, persistence, execution semantics, or deployment before implementation.

- **Step 4:** Review Documents 02, 05, and 06 together to confirm component ownership, task/agent state machines, and enforcement boundaries.

- **Step 5:** Review Documents 03 and 04 against the agreed domain contracts. Correct inconsistencies and record ADRs.

- **Step 6:** Approve and tag Architecture Baseline v1.0. Only then begin Phase 0/3 repository setup and implementation work.

- **Step 7:** Build the durable foundation milestone and demonstrate the worker-crash recovery acceptance scenario before introducing real model calls.

## 9. Definition of v1 success
### Functional
A user can define and run versioned DAG workflows, use controlled/versioned agents, route work to local or cloud models, invoke policy-governed tools, inspect execution state, and manage approvals through the API and dashboard.

### Operational
Tasks and events are durable; workers recover from crashes; retries and cancellation are bounded; provider failures are visible; artifacts are integrity-checked; backups can be restored.

### Security
Agent/model output is treated as untrusted; tool calls are authorized per invocation; secrets are protected; approval is action-bound and expiring; audit history is available.

### Engineering quality
P0 requirements have automated tests, schemas and migrations are versioned, core workflows are deterministic under test, and the system can be developed and run locally from documented instructions.
