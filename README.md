# Aegis

A local-first, hybrid local/cloud multi-agent orchestration platform.

## Project objectives

- Custom orchestration engine
- Dynamic, versioned agent definitions
- DAG-based workflow execution
- Local and cloud model providers
- Policy-governed tool execution
- Controlled agent autonomy
- Durable task scheduling and recovery
- API, visual dashboard, and monitoring

## Architecture

The initial architecture follows a modular-monolith design with independently
runnable API, orchestrator, and worker processes.

PostgreSQL is the system of record. The platform is designed for local-first,
single-user deployment in its initial release.

## Repository structure

- `backend/` — Python backend
- `frontend/` — React and TypeScript dashboard
- `docs/architecture/` — approved architecture specifications
- `docs/decisions/` — architecture decision records
- `docs/roadmap/` — project execution roadmap
- `infrastructure/` — local deployment infrastructure
- `scripts/` — development and maintenance scripts
- `tests/` — cross-component tests

## Development status

Phase 0 — Project workspace establishment.

No application implementation has started yet.

## Configuration

Copy `.env.example` to `.env` and adjust local development settings.
Never commit `.env` or real credentials.

## Architecture baseline

The architecture specifications and execution roadmap are maintained
under `docs/`. Implementation must follow the approved architecture baseline.
