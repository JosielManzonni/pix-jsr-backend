---
id: ticket-03-platform-conventions
title: "03 — Platform conventions: unified Problem Details and operational surface"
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
    target: ./02-platform-vault-green.md
tags:
  - ticket
  - pre-port-spec-correction
---

# 03 — Platform conventions: unified Problem Details and operational surface

**What to build:** Every service ticket can cite one set of platform rules and verify its contract with one command. Platform ADR 0002 fixes one Problem Details shape for all services (`type`, `title`, `status`, `detail`, `code`, `correlationId`, optional `instance`, optional `errors`), while each service keeps its own status mapping and constrains its own `code` values. Platform ADR 0003 and a new operational-surface spec define `GET /health` and `GET /ready` in every contract (no auth, no internals), metrics on a separate deployment-configured port, correlation and W3C trace context propagation, sensitive-data redaction, and the per-service readiness meaning. The observability context node points to both. A contract checker, runnable with `uv run`, validates any service contract against these rules and the OpenAPI 3.2.0 shape.

**Blocked by:** `./02-platform-vault-green.md`

**Allowed paths:** `docs/adr/`, `docs/specs/`, `docs/contexts/`, `scripts/check_contracts.py`

**Stage 1 test:** `akashic lint --vault docs --strict && ! uv run scripts/check_contracts.py decoding-service`

**Status:** done

- [x] Platform ADR 0002 records the unified shape and the explicit decision to keep each service's `400`/`422` mapping and `code` values, with the rejected alternative (one uniform status rule).
- [x] Platform ADR 0003 records the shared operational surface and that no standalone observability service is created.
- [x] The operational-surface spec has SHALL statements with Given/When/Then scenarios for `/health`, `/ready`, correlation echo or generation, trace context, and redaction (no Pix Payload, Pix Key, account data, Idempotency Key, or internal ID in logs, metrics, or traces).
- [x] Readiness is defined per context: SDUI when both documents load and validate; Decoding when startup completes; Payment when the database answers and the consumer runs.
- [x] The observability context node has `relates_to` or `depends_on` edges to ADR 0003 and the operational-surface spec.
- [x] The contract checker declares its dependencies inline (PEP 723) and needs no checked-in environment.
- [x] Given a service name, the checker fails unless the contract declares `openapi: 3.2.0`, parses, resolves every `$ref`, contains no `nullable` keyword, declares `/health` and `/ready` with `security: []`, uses the unified `ProblemDetails` shape, and has every inline example valid against its schema.
- [x] With `--fixtures` for `sdui-service`, the checker validates the configuration and screen resources against their schemas and fails when a Screen `featureId` does not resolve to a Feature.
- [x] With `--all`, the checker runs for all three services.
- [x] The Stage 1 test exits 0: the vault passes lint, and the checker rejects the not-yet-migrated decoding contract.

## Verification Evidence

- **Command**: `akashic lint --vault docs --strict && ! uv run scripts/check_contracts.py decoding-service`
- **Lint output**: `Lint result: valid = true, issues = 0`.
- **Checker output**: decoding-service rejected with 12 failures (`openapi-version` 3.0.3, 7 × `nullable`, missing `/health` and `/ready`, `ProblemDetails` missing `errors` and `instance`), exit 1.
- **Checker self-test**: a throwaway valid 3.2.0 contract (with `query`, `additionalOperations`, `allOf` Problem Details extension) passes; 14 deliberate breaks (nullable, missing `/ready`, bad examples, dangling `$ref`, wrong version, unconstrained `code`, and others) each exit 1.
- **Caveat**: `akashic lint` v0.1.0 exits 0 even when `valid = false`. Later gates also require `valid = true` in the lint output.
- **Verification Gate**: `VERDICT: PASSED`.
