---
id: adr-payment-001
title: "Payment Aggregate State Machine"
type: Decision
status: active
valid_from: 2026-07-29
artifact: adr
scope:
  system: pix-jsr-backend
  env: dev
relations: []
tags:
  - architecture
  - adr
  - payment
  - aggregate
  - state-machine
  - idempotency
---
# ADR 0001: Payment Aggregate State Machine

## Status

Active.

## Context

A client can repeat a Payment creation request. Two consumers can compete for
the same Payment Intent. The Executor outcome, not an HTTP command, sets the
Terminal State. When a route or a persistence helper changes the status
directly, it can bypass the lifecycle invariant and create a state that the
contract does not define.

The service also needs two separate idempotency boundaries: one for the
creation requests of a User, and one for the consumers that compete for a
pending Payment Intent.

The behavior is in [[rfc-payment-001]]. The Payment context node in the
platform vault (`docs/contexts/ctx-payment.md`) states the cross-service
boundary. The platform contract-first spec (`docs/specs/contract-first-boundaries.md`)
governs the contract.

## Decision

1. `Payment` is the aggregate that authorizes all status transitions. It has
   exactly these states and transitions:

   ```text
   created ──> confirmed
          └──> failed
   ```

   `created` is the initial state. `confirmed` and `failed` are Terminal
   States and never change. Any other transition fails with one stable
   invalid-transition domain error, and the Payment does not change.
2. The repository applies the aggregate transition when it finalizes a
   Payment Intent. The HTTP interface has no confirm command and no cancel
   command. The contract serializes only `created`, `confirmed`, and `failed`.
3. Creation idempotency is scoped to the Owner: one uniqueness rule on
   (Owner, Idempotency Key), plus a Request Fingerprint. The repository writes
   the Payment, its pending Payment Intent, and its idempotency record in one
   atomic write. An identical replay returns the original Payment. A different
   body with the same Owner and key is an idempotency conflict.
4. Execution idempotency is a Claim: one atomic conditional update that only
   one consumer can win. The Claim commits before the Executor call, so no
   database lock is held while the Executor runs. The consumer then uses the
   aggregate to persist `confirmed` or `failed`. It does no internal retry.

The Claim Lease and the handling of an expired Claim are in
[[adr-payment-002]].

## Rationale

- One aggregate that owns every transition makes the invariants testable
  without HTTP.
- A unique constraint plus a Request Fingerprint tells a replay from a
  conflicting reuse without a read-then-write race.
- A persisted conditional Claim coordinates consumers across threads,
  processes, and restarts. An in-memory lock does not.
- A Claim that commits before the Executor call keeps Executor latency out of
  the database lock.

## Consequences

### Positive

- State invariants are testable without HTTP.
- No operation can change a Terminal State through the aggregate.
- The unique constraint and the Request Fingerprint prevent duplicate
  creations for one Owner.
- A committed conditional Claim gives one consumer ownership of a Payment
  Intent.
- Executor latency does not hold a database lock.
- A failed execution has an explicit Terminal State, not an implicit retry
  loop.

### Negative

- A `failed` Payment is terminal. To try again, the User submits a new
  creation request with a new Idempotency Key.
- The in-process consumers depend on the uptime of the service.
- SQLite serializes writers. It is an initial data store, not a scale-out
  choice.
- The service implements its own operational surface (probes, metrics,
  correlation, trace context, redaction). The platform operational-surface
  spec (`docs/specs/operational-surface.md`) and platform ADR 0003
  (`docs/adr/0003-shared-operational-surface.md`) define these rules. No
  shared library exists yet.

## Rejected alternatives

### Status changes owned by the HTTP handlers

A handler that sets the status directly bypasses the aggregate invariant.
Rejected.

### In-memory execution locks

An in-memory lock does not coordinate across threads, processes, or restarts.
The persisted conditional Claim is the execution idempotency boundary.
Rejected.

### Internal Executor retries

An Executor failure sets the Payment to `failed`. A retry needs a new creation
request from the User. Rejected for this service.

### Richer lifecycle with confirm and cancel commands (superseded draft)

An earlier graph draft described a richer lifecycle with the states
`AWAITING_CONFIRMATION`, `AUTHENTICATING`, `PROCESSING`, `COMPLETED`,
`CANCELLED`, and `EXPIRED`. It also described the endpoints
`POST /payments/{paymentId}/confirm` and `POST /payments/{paymentId}/cancel`.
This draft is superseded. None of these states or endpoints is part of the
contract or of the required behavior. It is recorded here so that nobody reads
it as a requirement. Rejected.
