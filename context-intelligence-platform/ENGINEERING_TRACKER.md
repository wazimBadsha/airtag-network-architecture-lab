# Engineering Execution Tracker

**Project:** Context Intelligence Platform & Business Intelligence Copilot  
**Branch:** feat/context-intelligence-platform-mvp  
**Status:** Phase 0 bootstrap in progress  
**Handoff:** context-intelligence-platform-handoff.zip supplied 10 Dec 2026

## Operating rules
- Preserve the parent repository's Beacon Lab application; all platform files are isolated under this directory.
- Follow the supplied AGENTS.md, IMPLEMENTATION_PLAN.md and TECHNICAL_SPECS_AND_STARTERS.md as implementation authority. Version the source handoff documents here before feature work.
- Work strictly in phase order. Record exact files before each phase; tests and evidence before advancing.
- Never mark an acceptance criterion PASS without a reproducible command and result.
- Tenant isolation is P0: non-superuser app_user, FORCE ROW LEVEL SECURITY, transaction-local tenant context and application-layer authorization.
- No external action without explicit approval. Holdouts persist as HOLDOUT_SUPPRESSED and bypass approval and LLM drafting.
- Recommendations and Copilot runs must separate observed_facts, inferred_signals and unknown_gaps with exact event_id citations.
- No psychological/personality profiling. Redact names, email, phone and address before external LLM calls.

## Phase gates
| Phase | Scope | Status | Exit evidence |
|---|---|---|---|
| 0 | Monorepo scaffold, PostgreSQL + pgvector 0.8+, Redis, S3-compatible storage, CI, base migrations, telemetry foundation | IN PROGRESS | Compose health checks, migration validation, CI green |
| 1 | Contracts, messy CSV ingestion/quarantine, identity resolution, DPDP consent/erasure, forced RLS and cross-tenant tests | BLOCKED | All Phase 1 exit criteria and cross-tenant/DPDP tests green |
| 2 | Synthetic data, temporal memory, features, strategy router, evidence/policy, PII-safe LLM, 8-state Copilot | NOT STARTED | Contract, routing, memory, policy and Copilot tests green |
| 3 | Approval state machine, idempotent Action Gateway, holdout-aware outcomes | NOT STARTED | Negative dispatch, idempotency, consent, audit and attribution tests green |
| 4 | Six-screen Next.js workspace and end-to-end synthetic demo | NOT STARTED | E2E coverage of all six screens and lifecycle states |

## Phase 0 file plan
| File | Intent | Status |
|---|---|---|
| docker-compose.yml | PostgreSQL 16 + pgvector, Redis, LocalStack S3/SQS | ADDED |
| .env.example | Local secret/config placeholders | ADDED |
| db/migrations/001_initial_schema.sql | Tenant, customer, event, memory, recommendation and audit schema | ADDED — runtime validation pending |
| db/migrations/002_rls_policies.sql | FORCE RLS and least-privilege app role grants | ADDED — runtime validation pending |
| .github/workflows/context-intelligence-ci.yml | Bootstrap CI checks | ADDED |
| apps/api/src/telemetry.ts | OpenTelemetry bootstrap | NOT STARTED |
| apps/api/package.json and tsconfig.json | Strict TypeScript Fastify API foundation | NOT STARTED |
| apps/ml-worker/pyproject.toml | Python worker foundation | NOT STARTED |
| apps/web/package.json and next.config.ts | Next.js workspace foundation | NOT STARTED |
| apps/web/src/styles/tokens.css | Required --ci-* tokens | NOT STARTED |

## Mandatory acceptance scenarios
1. Cross-tenant RLS: Tenant A cannot read Tenant B across tenants, customers, events, memory, recommendations, Copilot runs, audit logs and pgvector HNSW search; unset tenant context fails closed; test as app_user.
2. Messy CSV: 10 valid, 2 duplicate and 3 malformed rows; valid rows ingest, duplicates are idempotent, malformed rows quarantine with row-level reasons.
3. Identity: normalized exact email/phone links at confidence 1.0; name-only ambiguity remains PROPOSED.
4. Strategy/decay: cold-start and mature thresholds route correctly; high-risk decisions remain rules-based; half-life halves temporal weight.
5. Human approval/holdout: pending, holdout, expired and revoked-consent dispatches fail; approved dispatch is idempotent; control outcomes remain distinct.
6. Evidence/privacy/Copilot: schemas validate, event citations exist, PII redaction and profiling guard pass, all eight Copilot states are tested.
7. DPDP: revoked consent blocks outreach; erasure scrubs PII across dependent tables and appends audit; app_user cannot UPDATE/DELETE audit_logs.

## Risks and decisions
- 2026-12-10: Target repository currently contains a separate Beacon Lab / AirTag Bluetooth application. Work is isolated in this subdirectory and feature branch; no existing application files are moved, deleted or rewritten.
- 2026-12-10: Google Sites edit URL was not readable through the connected access path. The uploaded ZIP is the current implementation authority.
- Schema and policies are starter artifacts only until tested against PostgreSQL 16 + pgvector 0.8+ as the actual app_user role.

## Execution log
| Date | Phase | Change / verification | Result |
|---|---|---|---|
| 2026-12-10 | 0 | Created isolated feature branch and platform project directory; added Compose, base schema, RLS policy, environment-based app_user initializer and CI bootstrap checks | Platform bootstrap CI PASS (run 48462657412); parent Beacon Lab CI PASS (run 48462657515); PostgreSQL migration runtime/RLS tests pending |
