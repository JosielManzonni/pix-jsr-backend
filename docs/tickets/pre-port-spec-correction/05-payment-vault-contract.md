---
id: ticket-05-payment-vault-contract
title: "05 — Payment vault and contract"
type: Architecture
status: resolved
valid_from: 2026-11-27
artifact: ticket
lane_type: docs
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: supported_by
    target: ../../specs/pre-port-spec-correction.md
  - type: depends_on
    target: ./03-platform-conventions.md
tags:
  - ticket
  - pre-port-spec-correction
---

# 05 — Payment vault and contract

**What to build:** A Rust implementer can build the Payment context from its vault and contract alone, and a crash can no longer leave a Payment in `created` forever. The Payment vault passes `akashic lint --strict`. It contains ADR 0001 (aggregate state machine), sanitized; a new ADR 0002 recording that an expired Claim fails the Payment instead of re-queueing it; and the promoted Payment lifecycle spec. The spec merges the RFC with the canonical OpenSpec requirements and adds: Payment History on the native `QUERY` method; the Claim Lease (default 300 s, configurable, always longer than the 30 s Executor timeout), swept every consumer tick to `failed` with the internal reason `EXECUTION_LEASE_EXPIRED`; late Executor results discarded and logged without sensitive fields; SQLite WAL mode with a busy timeout; and fixed-width UTC RFC 3339 timestamps. User, Owner, and Payee replace "caller" and "payer". The contract moves to OpenAPI 3.2.0 and declares history as a `query` operation.

**Blocked by:** `./03-platform-conventions.md`

**Allowed paths:** `payment-service/docs/`, `payment-service/contracts/openapi.yaml`, `payment-service/AGENTS.md`

**Stage 1 test:** `akashic lint --vault payment-service/docs --strict && uv run scripts/check_contracts.py payment-service`

**Status:** done

- [x] The vault has `adr/0001-aggregate-state-machine.md`, `adr/0002-expired-claim-fails-intent.md`, and `specs/payment-lifecycle.md`. The legacy `adrs/` and `rfcs/` folders are gone.
- [x] ADR 0002 records the trade-off: at-most-once execution against a non-idempotent Executor, with re-queue to `pending` as the rejected alternative.
- [x] ADR 0001 keeps the superseded richer-lifecycle record as a rejected alternative, and the `openpix_observability` wording is replaced by a reference to the platform operational-surface spec.
- [x] The spec keeps every OpenSpec scenario. It drops the "served contract declares post" scenario and adds scenarios for: history served on `QUERY`; `POST` on the history path returning `405`; lease expiry failing the Payment; a late Executor result leaving the Terminal State unchanged; and the Executor timeout failing the Payment.
- [x] The spec has a real purpose section, and its persistence requirements state WAL mode, the busy timeout, and fixed-width UTC timestamps for keyset ordering.
- [x] The contract declares `openapi: 3.2.0` and version `1.1.0`, declares `/payments/history` under `query:`, and contains no `x-runtime-method` and no `post` on that path.
- [x] Every `nullable: true` is converted to a type union with `"null"`.
- [x] `ProblemDetails` uses the unified shape. Every status mapping and `PAYMENT_*` code is unchanged, including `422` for a missing `Idempotency-Key`.
- [x] The service agent guidance names the vault, the glossary, the spec, and the Stage 1 command, and says that the Python code is frozen legacy.
- [x] The Stage 1 test exits 0.

## Verification Evidence

- **Lane**: `payment-vault-contract` (Herdr worktree lane, session 99061921), lane commit `cb17c99`, merged into `docs/akashic-vault-migration` as `3a63ac5`.
- **Command** (lint verdict checked, because `akashic lint` v0.1.0 exits 0 on an invalid vault): `akashic lint --vault payment-service/docs --strict | grep -q 'valid = true' && uv run scripts/check_contracts.py payment-service`
- **Output**: `Lint result: valid = true, issues = 0`; `PASSED: 1 service(s): payment-service`. Re-run by the orchestrator on the lane branch and again after the merge (Stage 2: all four vaults valid, `--all` PASSED).
- **Scope**: lane diff limited to `payment-service/docs/`, `payment-service/contracts/openapi.yaml`, `payment-service/AGENTS.md`; no `*.py` change against `python-reference-v1`.
- **Glossary candidates** (not yet added): Late Executor Result, Lease Sweep, Executor Timeout.
- **Verification Gate**: `VERDICT: PASSED`.
