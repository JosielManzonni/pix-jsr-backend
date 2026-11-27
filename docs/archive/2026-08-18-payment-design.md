---
id: evidence-2026-08-18-payment-design
title: "Design Record: Add the Payment Service (2026-08-18)"
type: Evidence
status: archived
valid_from: 2026-08-18
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: relates_to
    target: ctx-payment
tags:
  - evidence
  - archive
  - payment
  - design
---
# Design Record: Add the Payment Service

This node keeps the design record of the archived change
`add-payment-service` (2026-08-18). Implementation details of the first
implementation language are removed. The decisions are kept. The current
Payment behavior is in the Payment vault at `payment-service/docs/`.

## Context

- Payment was a documented boundary only. The root agent guidance said not to
  create it. This change lifted that gate and implemented `payment-service/`.
- A design interview on 2026-08-08 and 2026-08-09 set the product decisions.
  The BACEN canon was the domain reference. It is now indexed by
  [[ref-bacen-pix-dict]].
- The stale generated knowledge graph contained an earlier Payment RFC and ADR
  (2026-07-29). They described a richer lifecycle (`AWAITING_CONFIRMATION`,
  `AUTHENTICATING`, `PROCESSING`, `COMPLETED`, `CANCELLED`, `EXPIRED`),
  confirm and cancel endpoints, and notes from an earlier implementation
  language. The design interview simplified this. The recovered documents had
  to be updated, and the narrower scope had to be recorded.
- Conventions: contract-first (the contract is authoritative, and the models
  are generated from it), Problem Details with `code` and `correlationId`,
  `X-Correlation-ID`, and an operational surface (health, readiness, and a
  metrics port).

## Goals

- Create `payment-service/` with the repository conventions.
- `POST /payments` with an Idempotency Key, `GET /payments/{id}`, and
  `QUERY /payments/history`.
- Persistence behind a repository and data source, with two idempotency
  layers.
- An in-process consumer, and an Executor port with an in-repository Pedro Bank
  fake.
- Domain model: a User has Pix Keys, and the account data is on the Pix Key.
  Each User sees only the Payments that the User owns.
- The full operational surface from the first day.
- Recover and write the Payment documents (context, RFC, ADR), and lift the
  root gate.

## Non-goals

- Kafka or any external broker; outbox or event sourcing.
- A real bank integration (HTTP Executor); mTLS or CA validation
  infrastructure.
- DICT operations (key registration, portability, claims, registry).
- An Open Finance Brasil client (a documented future data source).
- Payee-side flows; cancel, expire, or refund; webhooks; richer lifecycle
  states.
- Any change to the SDUI, Decoding, or Observability contexts.

## Decisions

- **Own service, contract-first.** `payment-service/contracts/openapi.yaml`
  version `1.0.0` is authoritative, and the models are generated from it. This
  mirrors the other services.
- **Consumes Decoded Instruction data, never raw payloads.** `POST /payments`
  carries normalized fields (Payee Pix Key, amount, and others). The schema has
  no BR Code field. The service makes no runtime call to the Decoding service.
  The client composes the two calls.
- **Repository and data source boundary.** A `PaymentRepository` port. The
  first data source is SQLite: a transactional file with no infrastructure.
  Rejected: in-memory storage (not safe across restarts) and Postgres (an
  infrastructure stack that the design interview deferred). The port keeps the
  swap open.
- **Two idempotency layers.**
  1. Creation: the Idempotency Key and a Request Fingerprint, with a unique
     constraint per User. A replay returns the original Payment. The same key
     with a different body returns `409`.
  2. Execution: an atomic conditional Claim on the Payment Intent row (one
     `UPDATE ... WHERE status='pending'`) is the lock. No Redis.
- **In-process consumer pool.** The Claim runs in its own short transaction.
  Then the consumer calls the Executor synchronously, with no database lock
  held, so high latency is tolerated. Then the consumer stores the Terminal
  State. There are no internal retries. An Executor failure makes the Payment
  `failed` with a reason. The User retries with a new Payment.
- **Executor port and Pedro Bank fake.** The fake is in the repository. It
  confirms deterministically by default, supports failure injection for tests,
  and uses no network. An HTTP adapter comes later.
- **State machine: `created` to `confirmed` or `failed`.** Terminal States are
  immutable. This supersedes the richer lifecycle of the graph draft: no
  confirm or cancel endpoints, and no `AWAITING`, `AUTHENTICATING`,
  `PROCESSING`, `CANCELLED`, or `EXPIRED` states yet.
- **Money.** Exact decimal, BRL only, `0 < amount <= 9,999,999.99`,
  serialized as a JSON string that matches `^\d+\.\d{2}$`. JSON numbers are
  rejected, because floating-point values lose precision.
- **Payment History through HTTP QUERY (RFC 10008, June 2026).** The runtime
  served `QUERY`. OpenAPI 3.0.3 and 3.1 could not declare `query`, so the
  contract declared `post` with an extension that named the runtime method.
  Keyset pagination, newest first, with an opaque cursor over
  `(created_at, id)`. Limit default 50, maximum 100. Response
  `{items, nextCursor}`. Scoped to the Owner. Every item carries `status`. No
  filters yet. (Later note: the pre-port spec correction moves the contract to
  OpenAPI 3.2.0 and a native `query` operation. See
  [[spec-pre-port-spec-correction]].)
- **Authentication: an API key identifies the User.** A static configured map
  from key to User. Otherwise `401` Problem Details. mTLS with a CA root is a
  documented deployment gate. No validation infrastructure is built.
- **Pix identity model from the canon.** A User (a person, with CPF or CNPJ)
  has one or more Pix Keys. The account data (participant, branch, number,
  type: the DICT Entry shape) is data on the Pix Key. There is no Account
  entity and no DICT operation.
- **Operational surface from the first day.** `/health` and `/ready` are in
  the contract. Metrics are on a separate port. Logs are structured and contain
  no sensitive material. W3C Trace Context and build information are present.
  A shared observability package was planned for this. It did not exist,
  because no observability service exists. The service therefore wired health,
  readiness, metrics, structured logs, and correlation directly, to swap to the
  shared package later.
- **Financial response safety.** `/payments` responses carry
  `Cache-Control: no-store`. Pix Keys, account data, Idempotency Keys, and
  internal IDs never appear in logs, metrics, or traces.
- **Documentation.** The change writes the Payment RFC and ADR as source
  Markdown. They are recovered from the stale graph and updated to these
  decisions, and the superseded parts of the graph draft are marked. The change
  updates the Payment context node, resolves the index links, and lifts the
  root payment gate. The generated graph is not rebuilt, because the rebuild
  script does not exist.

## Risks and trade-offs

- **QUERY support across proxies and clients.** The contract kept the `post`
  declaration so that code generators and gateways keep working. An
  integration test covers the runtime `QUERY`.
- **The in-process consumer couples execution to service uptime.** Acceptable
  for the first slice. The Payment Intent table and the Executor port keep the
  migration path to Kafka or an outbox open.
- **SQLite has a single writer.** Acceptable for development and early load.
  The repository port isolates the swap.
- **Static API keys.** Development-grade authentication. mTLS with a CA stays
  the deployment gate.
