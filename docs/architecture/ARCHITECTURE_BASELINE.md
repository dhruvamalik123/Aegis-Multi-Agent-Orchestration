# Aegis Architecture Baseline

- Version: 1.0-draft
- Date: 2026-12-13
- Status: Under Phase 0 review
- Project root: D:/Aegis

## 1. Project Objective

Build a reusable, local-first, hybrid multi-agent orchestration platform
with a custom orchestration engine, dynamic versioned agents, controlled
autonomy, a public API, a visual dashboard, and monitoring.

## 2. Established Architectural Directions

| ID | Decision | Direction |
|---|---|---|
| A-01 | Deployment | Local-first |
| A-02 | Model providers | Hybrid local and cloud |
| A-03 | Orchestration | Custom implementation |
| A-04 | Application structure | Modular monolith |
| A-05 | Execution processes | Separate API, orchestrator, workers |
| A-06 | Persistence | PostgreSQL |
| A-07 | Workflow model | DAG-based |
| A-08 | Coordination | Hierarchical |
| A-09 | Agents | Dynamic and versioned |
| A-10 | Autonomy | Controlled and policy-governed |
| A-11 | Communication | Event and command separation |
| A-12 | Interfaces | API-first |
| A-13 | User interface | Independent dashboard |
| A-14 | Authorization | Capability-based permissions |
| A-15 | Task scheduling | Durable database-backed queue |
| A-16 | Observability | OpenTelemetry instrumentation |

These are established design directions, not proof that every
implementation detail has been finalized.

## 3. Decisions Requiring Engineering Review

| ID | Subject | Required outcome |
|---|---|---|
| R-01 | Local authentication | Select session/token strategy |
| R-02 | Task claiming | Finalize PostgreSQL concurrency strategy |
| R-03 | Artifact storage | Define storage layout and atomic writes |
| R-04 | Memory retrieval | Select initial retrieval strategy |
| R-05 | Event retention | Define retention and archival rules |
| R-06 | Provider capabilities | Define normalized capability contract |
| R-07 | Sandboxing | Finalize Windows/WSL2 execution boundaries |
| R-08 | GPU telemetry | Define local inference usage accounting |

## 4. Authoritative Documents

| Document | Responsibility |
|---|---|
| 00 | Document register and readiness |
| 01 | System requirements |
| 02 | Component design |
| 03 | Database design |
| 04 | API and integration |
| 05 | Agent and execution protocol |
| 06 | Security and reliability |
| 07 | Project execution roadmap |

## 5. Phase 0 Completion Requirements

- Review and approve the requirements specification.
- Resolve architecture review items.
- Reconcile component boundaries and database design.
- Review API and integration contracts.
- Review security and reliability requirements.
- Establish accepted ADRs for significant decisions.
- Freeze the architecture baseline.
- Approve the first implementation milestone.

## 6. Implementation Gate

No major application implementation begins until the architecture
baseline is formally approved.

Phase 0 workspace setup, documentation, review, and architecture
validation are permitted before that gate.

## 7. Change Control

Any change to an accepted architectural decision must be documented
in a new ADR, reviewed against affected specifications, and approved
before implementation.
