---
id: adr-decoding-001
title: "Stateless Payload Decoding"
type: Decision
status: active
valid_from: 2026-08-05
artifact: adr
scope:
  system: pix-jsr-backend
  env: dev
relations: []
tags:
  - architecture
  - adr
  - decoding
  - stateless
  - pix
  - contract-first
---
# ADR 0001: Stateless Payload Decoding

## Status

Active.

## Context

The backend is a monorepo of services with independent ownership. To decode a
BR Code is a pure operation: a Pix Payload goes in, and a Decoded Instruction
comes out. Without an explicit boundary, decoding could leak into payment
creation, persistence, or PSP rules. That leak would couple parsing to the
Payment lifecycle.

A raw Pix Payload is opaque. It carries the Pix Key, the Mode, the amount, the
txid, and the Merchant data in an ASCII TLV chain. Clients, including the
Payment context, need one deterministic and validated answer, not ad hoc
parsing. Without one boundary, each service would implement the Pix rules
again, and the implementations would disagree about the CRC, the charset, and
the key formats.

The Decoding context sits in the platform context map (`CONTEXT-MAP.md`). It
follows the platform contract-first rules (platform spec `rfc-platform-001`,
`docs/specs/contract-first-boundaries.md`). It produces the Decoded Instruction
that a client copies into a Payment creation request. The Observability context
observes it.

## Decision

`decoding-service` is a stateless service:

- It exposes one strict operation: `POST /decode/v1/pix-payloads`. It also
  exposes the platform operational probes `GET /health` and `GET /ready`.
- It persists nothing, and it never creates a payment.
- It rejects an invalid payload (CRC mismatch, currency other than BRL,
  malformed TLV, unknown key format) with `422` and a Problem Details document.
  It is never lenient.
- It is contract-first. `contracts/openapi.yaml` is the only interface. The
  service serves this document verbatim as its published schema. It never
  generates a schema at runtime that could diverge from the contract.
- The request, response, and error-code types of the implementation are
  derived from the contract, by code generation or by an equivalent check. A
  `code` value is never written by hand outside the `DecodeErrorCode` enum of
  the contract.
- The CRC16 routine is specified by its parameters and its known-answer
  vectors, not by a library routine. Any implementation that produces the
  vectors is acceptable.

The behavior is in the Pix payload decoding spec
([[rfc-decoding-001]], `specs/pix-payload-decoding.md`).

## Rationale

- A pure function with one strict operation is simple to test in isolation and
  simple to reuse.
- A client must get one deterministic answer. A "maybe" answer moves the
  decision to every client, and each client then decides differently.
- Decoding and payment creation have different lifecycles. A boundary between
  them keeps one bounded context per service.
- A contract that the service serves verbatim cannot drift from the published
  contract.

## Consequences

### Positive

- Parsing and interpretation are testable in isolation and reusable.
- The Payment context uses the Decoded Instruction directly and does not
  implement the Pix rules again.
- Payloads and Pix Keys are never persisted or logged. This reduces the
  surface of sensitive data.
- One contract prevents drift between the served schema and the published
  schema.

### Negative

- The strict rules reject non-conformant BR Codes that some issuers emit. A
  lenient mode is a possible follow-up if a concrete client needs it.
- The Decoded Instruction is a first version of the schema. The Payment context
  can require additive changes.

## Rejected alternatives

### Separate validate and interpret operations

Two operations (validate, then interpret) add a round trip and a second
contract surface. The client can use the Decoded Instruction directly. Not
needed now. Rejected.

### Lenient decoding with warnings in the response

A service that answers "maybe" is a source of defects. Clients need one
deterministic answer. Rejected.

### Decode and start the payment in the same service

To create or persist a payment belongs to the Payment context. To join the two
operations couples parsing to the Payment lifecycle and breaks the rule of one
bounded context per service. Rejected.

### Persist payloads or decoded instructions

Persistence breaks the stateless boundary and increases the exposure of
sensitive data. Rejected.

## Evidence

These observations come from the first implementation, which is frozen at the
tag `python-reference-v1`:

- The implementation served a schema equal to `contracts/openapi.yaml`, and a
  test asserted the equality.
- The CRC16 routine matched six external known-answer vectors (`A5C7`, `F1E4`,
  `90CA`, `B659`, `9182`, `2D75`). One published vector declared a CRC that did
  not match its input. Its CRC was computed again with an independent
  CRC16-CCITT-FALSE routine, and the corrected value (`B659`) is the one the
  spec records.
- The vector `2D75` decodes as a dynamic, Location-based instruction (tag
  26.25) without a Pix Key.
- A multi-model review after the implementation produced findings. All of them
  were handled. One of them set the scope of dynamic Location support: a
  dynamic payload carries a Pix Key or a Location, never both.

## Superseded

None.
