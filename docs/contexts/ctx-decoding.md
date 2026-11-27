---
id: ctx-decoding
title: "Pix Payload Decoding Context"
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
    target: ctx-payment
  - type: relates_to
    target: ref-bacen-pix-dict
tags:
  - context
  - decoding
  - pix
  - br-code
---
# Pix Payload Decoding

## Responsibility

The Decoding context validates and normalizes Pix Payloads (BR Codes). Its
output is a Decoded Instruction. Decoding is stateless. To create or store a
Payment is the responsibility of the Payment context.

The client copies the normalized fields of a Decoded Instruction into a Payment
creation request. Decoding never calls Payment.

## Service vault

The Decoding decisions and specs are in the Decoding vault at
`decoding-service/docs/`. The contract is
`decoding-service/contracts/openapi.yaml`.

## Domain reference

The BACEN Pix documents are the reference for the Pix domain model. See
[[ref-bacen-pix-dict]].

## Related contexts

- [[ctx-platform]]
- [[ctx-payment]]
- [[ctx-observability]]
