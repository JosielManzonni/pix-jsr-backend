---
id: evidence-2026-08-06-decoding-design
title: "Design Record: Add the Pix Decoding Service (2026-08-06)"
type: Evidence
status: archived
valid_from: 2026-08-06
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: relates_to
    target: ctx-decoding
tags:
  - evidence
  - archive
  - decoding
  - design
---
# Design Record: Add the Pix Decoding Service

This node keeps the design record of the archived change
`add-pix-decoding-service` (2026-08-06). Implementation details of the first
implementation language are removed. The decisions and the council review
findings are kept. The current Decoding behavior is in the Decoding vault at
`decoding-service/docs/`.

## Context

- At the time, the SDUI service was the only implemented service. It was
  contract-first: the contract was authoritative, and the models were generated
  from it. It used typed request context extraction, Problem Details with
  `code` and `correlationId`, and ETags.
- The platform RFC and ADR fixed the cross-service conventions. Each service
  owns its OpenAPI contract. The only interface between services is the
  contract. HTTP errors use Problem Details. Correlation and W3C Trace Context
  cross service boundaries. API version, contract version, and content revision
  are distinct concepts.
- The Decoding context node fixed the boundary. Decoding validates and
  normalizes Pix Payloads (BR Codes). Its output is an interpreted instruction
  (now named Decoded Instruction). To create or store a Payment belongs to the
  Payment context. Decoding is stateless.
- No Decoding RFC or ADR existed. The links to them were broken. The root agent
  guidance told agents not to create the other contexts.
- No mobile client existed. Verification therefore did not depend on a
  Renderer or an app. Unit tests and integration tests against the HTTP
  interface were the verification path, as for SDUI.

## Goals

- A runnable Decoding service. It turns a raw Pix Payload into a normalized,
  interpreted instruction through one endpoint, with strict validation.
- Contract-first with models generated from the contract, as in the SDUI
  service, so that the monorepo keeps one consistent shape.
- Documentation brought in line: the Decoding RFC and ADR, link updates, and
  the root agent-guidance gate lifted.
- Spec constants (key formats, txid, charset and length rules, CRC algorithm,
  currency) sourced from the official Pix and EMV references and verified
  during implementation.

## Non-goals

- To create or store Payments (Payment context, future change).
- Static or dynamic QR payment initiation semantics, scheduling, or PSP logic.
- Any UI, Renderer, or mobile-facing surface.
- Admin or publication workflows, persistence, or state of any kind.
- Observability endpoints. The Observability context is a separate future
  change.

## Decisions

### Single strict endpoint: `POST /decode/v1/pix-payloads`

One endpoint accepts `{"payload": "<raw BR Code>"}`. It returns the
interpreted instruction, or a `422` Problem Details document for any invalid
input: parse error, CRC mismatch, missing mandatory field, non-BRL currency, or
invalid key.

Rejected alternatives:

- `GET` with a query parameter. Payloads are too long for URLs, and proxies can
  log URLs.
- A two-phase validate-then-interpret split. Not needed: the Payment context
  can consume the instruction directly.
- Lenient warnings in the response. A decoding service that answers "maybe"
  causes defects. Clients need one deterministic answer.

### EMV TLV parsing with Pix-specific interpretation

The service parses the payload as an EMV TLV chain (`TT` `LL` `data`). This
includes the sub-TLV inside tag `26` (merchant account information) and tag
`62` (additional data). The interpretation layer produces:

- an optional Pix Key with its detected Key Type (CPF, CNPJ, phone, email, or
  EVP), and an optional dynamic Location (tag `26.25`);
- the Mode: static (PIM `11` or absent) or dynamic (PIM `12`);
- the amount (a string with 2 decimals), txid, description, Merchant name and
  city, MCC, and the CRC16-CCITT verification result.

Dynamic Mode requires exactly one Payee source: a Pix Key (tag `26.01`) XOR a
Location (tag `26.25`). Both sources together are invalid. No source is a
missing mandatory field. Static Mode requires a Pix Key and ignores tag
`26.25`.

Raw parsing and semantic interpretation are separate modules. The parser is
therefore reusable and testable alone.

### The Decoding service mirrors the SDUI service layout

The contract is authoritative and the models are generated from it. HTTP
handling, pure helpers (CRC, key validation, TLV), and tests are separate.
Unit tests cover the helpers. Integration tests cover the HTTP interface.
Problem Details reuse the SDUI shape (`type`, `title`, `status`, `detail`,
`code`, `correlationId`). There is no ETag and no caching, because responses
are derived, not stored.

### Spec limits live in one constants module, sourced from the Pix manual

Key patterns, txid rules, charset, per-field length limits, currency code, and
CRC parameters are constants in one module. Each constant has a source comment
that references the BACEN Pix manual or the EMVCo QRCPS section. The
implementation verifies each constant against the official references before
the contract is final. No value comes from memory.

### Documentation is part of the change

The change writes the Decoding RFC (`pix-payload-decoding-boundary`) and the
Decoding ADR (`stateless-payload-decoding`) with frontmatter relations. It
updates the Decoding context node and the architecture index links, and it
lifts the root agent-guidance gate. The generated knowledge graph is not edited
by hand and cannot be rebuilt, because its build script does not exist.

### Council review amendments

A multi-model review after implementation made the validation stricter. It did
not change the contract shape. (The dynamic Location was added by an explicit
scope decision.) The amendments:

- Canonical non-descending tag order at each TLV level. The final CRC tag `63`
  is exempt from the numeric comparison.
- CPF and CNPJ check-digit validation. Keys with all digits equal are rejected.
- EVP as a canonical RFC 4122 version-4 UUID.
- A linear-time email check.
- `MCC` matches `^\d{4}$` when present.
- Merchant name and city are not empty.

The CRC used a standard-library routine with the same parameters and scope
(CRC16-CCITT-FALSE). Accepted risk: the order rule rejects payloads with
ordinary descending unknown tags. Leniency is a follow-up if a real issuer
breaks the rule.

## Risks and trade-offs

- **Spec drift.** Wrong key patterns or limits would silently accept invalid
  payloads or reject valid ones. Mitigation: the constants are in one place,
  with source references, and are verified against the official documents.
- **Strictness rejects real-world payloads.** Some issuers produce
  non-conformant BR Codes (bad CRC handling, non-ASCII characters). Accepted:
  strictness is the documented contract. Leniency can follow if a real client
  needs it.
- **Contract shape churn.** The instruction schema is a first guess. The
  Payment context can need more fields later. Mitigation: additive evolution is
  the platform rule, and a breaking change requires a new version.
- **The knowledge graph stays stale.** The derived JSON-LD graph cannot be
  regenerated in this repository. Accepted and documented. (Later note: the
  generated graph was deleted. See [[adr-0004-retire-openspec-vault-topology]].)
