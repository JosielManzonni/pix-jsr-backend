---
id: adr-payment-002
title: "An Expired Claim Fails the Payment"
type: Decision
status: active
valid_from: 2026-11-27
artifact: adr
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: depends_on
    target: adr-payment-001
tags:
  - architecture
  - adr
  - payment
  - claim-lease
  - execution
  - at-most-once
---
# ADR 0002: An Expired Claim Fails the Payment

## Status

Active.

## Context

A consumer claims a pending Payment Intent, commits the Claim, and then calls
the Executor ([[adr-payment-001]]). When the consumer stops after the Claim
and before finalization (for example, the process crashes), nothing finalizes
the Payment Intent. The Payment stays in `created` forever, and the User never
gets a Terminal State.

The Executor is not idempotent. The service cannot ask it whether a call
already moved money, and a second call for the same Payment can move money a
second time.

The behavior is in [[rfc-payment-001]].

## Decision

1. Every Claim has a Claim Lease. The default Claim Lease is 300 seconds. The
   deployment can configure it.
2. Every Executor call has a timeout. The default timeout is 30 seconds. The
   Claim Lease is always longer than the Executor timeout. The service does
   not start when the configuration breaks this rule.
3. On each tick, the consumer sweeps the expired Claims. For each Payment
   Intent whose Claim Lease expired before finalization, the sweep sets the
   Payment to `failed` and consumes the Payment Intent, with the internal
   reason `EXECUTION_LEASE_EXPIRED`. The sweep never calls the Executor and
   never returns the Payment Intent to `pending`.
4. An Executor result that arrives after the Claim Lease expired is late. The
   service discards it and does not change the Payment. It writes one log
   entry without sensitive fields.

The service gives at-most-once execution: the Executor is called at most once
for each Payment.

## Rationale

- At-most-once execution is the only safe guarantee with a non-idempotent
  Executor. A second call can move money twice. A User can repair a `failed`
  Payment with a new request. A User cannot undo money that moved twice.
- A timeout that is shorter than the Claim Lease makes a slow Executor call
  fail through the normal path before the sweep can act. The sweep then
  handles only a consumer that stopped.
- A sweep on each consumer tick needs no separate process and no scheduler.
- A Terminal State never changes ([[adr-payment-001]]). A late result must not
  overwrite the `failed` state that the sweep wrote.

## Consequences

### Positive

- A crash can no longer leave a Payment in `created` forever. Every Payment
  reaches a Terminal State within the Claim Lease plus one consumer tick,
  after a consumer runs again.
- The Executor is called at most once for each Payment.
- Recovery needs no extra process.

### Negative

- When the Executor moved the money but the consumer stopped before
  finalization, the Payment is `failed` although the money moved. The service
  cannot detect this case. Reconciliation with the Executor is out of scope.
- A Payment that a crashed consumer claimed stays in `created` until its Claim
  Lease expires and a consumer runs.
- The configuration must keep the Claim Lease longer than the Executor
  timeout.

## Rejected alternatives

### Re-queue an expired Claim to `pending`

The sweep could return the Payment Intent to `pending`, so that another
consumer claims it and calls the Executor again. This gives at-least-once
execution. With a non-idempotent Executor, a second call can move money twice
for one Payment. Rejected.

### No Claim Lease

Without a lease, a Payment that a stopped consumer claimed stays in `created`
forever. This is the defect that this decision fixes. Rejected.

### A separate recovery process

A separate process could find and fail the expired Claims. But it adds a
process to deploy and monitor, and the consumer tick already runs at a regular
interval. Rejected.
