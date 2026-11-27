---
id: evidence-2026-08-18-payment-retrospective
title: "Retrospective: Add the Payment Service (2026-08-18)"
type: Evidence
status: archived
valid_from: 2026-08-18
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: relates_to
    target: ctx-payment
  - type: relates_to
    target: evidence-2026-08-18-payment-design
tags:
  - evidence
  - archive
  - payment
  - retrospective
---
# Retrospective: Add the Payment Service

This node keeps the retrospective of the archived change
`add-payment-service` (2026-08-18). Local environment details are removed.

## What shipped

The Payment service shipped as a contract-first service with:

- a three-state Payment lifecycle;
- SQLite persistence;
- two idempotency layers;
- an atomic Payment Intent consumer that uses the Pedro Bank fake Executor,
  with no internal retries;
- the API, including `QUERY` Payment History;
- the operational surface;
- the service RFC and ADR, and the updates to the architecture notes and the
  root gate.

## What went well

Test-first slices, verification gates, the review fix loop, and the contract
parity tests worked well. The direct observability wiring was recorded as a
deviation, because the shared package did not exist.

## What to watch next time

- `QUERY` tooling and proxy support stay a risk.
- SQLite has a single writer, and the consumer runs in the service process.
- The generated graph is stale, because the rebuild script does not exist.

## Follow-ups

- Integrate a future observability service or shared package.
- Replace the Pedro Bank fake with a real Executor.
- Rebuild the generated graph when the rebuild script exists. (Later note: the
  generated graph was deleted instead. See
  [[adr-0004-retire-openspec-vault-topology]].)
