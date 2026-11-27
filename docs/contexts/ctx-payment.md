---
id: ctx-payment
title: "Payment Lifecycle Context"
type: Context
status: active
valid_from: 2026-07-29
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: depends_on
    target: ctx-platform
  - type: depends_on
    target: adr-platform-001
  - type: relates_to
    target: ref-bacen-pix-dict
tags:
  - context
  - payment
  - idempotency
  - state-machine
---
# Payment Lifecycle

## Responsibility

The Payment context owns the Payment aggregate: amount and currency
validation, state transitions, idempotency, persistence, and results.

The `payment-service` creates Payments from normalized data. An Executor
executes them asynchronously. The service does not accept a raw BR Code. It
does not know SDUI Components. It does not decide how a Pix Payload is read.

An earlier, richer lifecycle had confirm and cancel commands. That lifecycle is
superseded. It is not implemented behavior.

## Service vault

The Payment decisions and specs are in the Payment vault at
`payment-service/docs/`. The contract is
`payment-service/contracts/openapi.yaml`.

## Domain reference

The BACEN Pix and DICT documents are the reference for the User, Pix Key, and
account data model. See [[ref-bacen-pix-dict]].

## Related contexts

- [[ctx-platform]]
- [[ctx-decoding]]
- [[ctx-sdui]]
- [[ctx-observability]]
