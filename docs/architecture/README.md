# Aegis Architecture Pack

## Start here
1. **07_Project_Execution_Roadmap.docx / .md** — the controlling step-by-step project sequence.
2. **00_Architecture_Document_Register_and_Readiness_Plan.docx** — document register and architecture-readiness checks.
3. Follow the roadmap's reading order; do not try to implement all specifications at once.

## Specification documents
- 01 — System Requirements Specification
- 02 — Component Design Specification
- 03 — Database Design Specification
- 04 — API and Integration Specification
- 05 — Agent and Execution Protocol
- 06 — Security and Reliability Specification

## Recommended immediate action
Review the v1 requirements, close the architecture decisions that affect security/persistence/execution, reconcile the component and protocol designs, then approve the architecture baseline. The first implementation milestone is the durable foundation (database, event history, task leases, worker lifecycle, and crash recovery), not autonomous agent behavior.

