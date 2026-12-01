---
id: rfc-payment-001
title: "Payment Lifecycle and Idempotency"
type: Architecture
status: active
valid_from: 2026-07-29
artifact: spec
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: depends_on
    target: adr-payment-001
  - type: depends_on
    target: adr-payment-002
tags:
  - spec
  - payment
  - lifecycle
  - idempotency
  - state-machine
  - claim-lease
---
# Payment Lifecycle and Idempotency

## Purpose

A User sends money to a Payee through a Payment. The User must be able to
repeat a creation request safely, see the current status of each Payment, and
read the Payment History. Every Payment must reach a Terminal State, and the
Executor must never move money twice for one Payment.

This spec defines the observable behavior of the Payment context: creation,
idempotency, the lifecycle, asynchronous execution, the Claim Lease,
retrieval, Payment History, money, persistence, errors, and data hygiene. The
Given/When/Then scenarios are the acceptance suite for any implementation.

The rationale and the rejected alternatives are in [[adr-payment-001]]
(aggregate state machine and idempotency) and [[adr-payment-002]] (an expired
Claim fails the Payment).

## Scope

- The contract is `payment-service/contracts/openapi.yaml`, version `1.1.0`.
  It is the only interface of the service.
- Version `1.1.0` removes the `post` operation on `/payments/history` and
  declares the `query` operation. This is a correction, not an incompatible
  change: the runtime served Payment History only on `QUERY`, so no client could
  use the declared `post`. The platform rule that an incompatible change needs a
  new public version (`docs/specs/contract-first-boundaries.md`) therefore does
  not apply.
- The service accepts only normalized fields. It never parses a Pix Payload
  and never calls the Decoding context at runtime. A client composes the
  Decoding and Payment calls at the contract boundary.
- The service performs no DICT operation.
- The platform rules apply: the unified Problem Details shape (platform ADR
  0002, `docs/adr/0002-unified-problem-details.md`) and the operational
  surface (platform spec `docs/specs/operational-surface.md`). This spec
  states only the Payment values of these rules.

## Requirements

### Requirement: Payment creation

The service SHALL expose `POST /payments`. It SHALL create a Payment from
normalized fields and SHALL enqueue a pending Payment Intent in the same
atomic write. That write SHALL commit the Payment, the Payment Intent, and the
idempotency record together, or none of them.

The request SHALL carry a valid API key and an `Idempotency-Key` header. The
body SHALL carry `payeePixKey` and `amount`, and MAY carry `description`. The
schema SHALL NOT accept a field for a raw Pix Payload.

#### Scenario: Successful creation

- **Given** a User with a valid API key
- **When** the User sends `POST /payments` with a valid body and an
  `Idempotency-Key`
- **Then** the response status is `201`
- **And** the body is a Payment whose `status` is `created` and whose `id`,
  `createdAt`, and `updatedAt` are set
- **And** exactly one pending Payment Intent exists for that Payment

#### Scenario: Missing Idempotency-Key

- **Given** a User with a valid API key
- **When** the User sends `POST /payments` without the `Idempotency-Key`
  header
- **Then** the response status is `422`
- **And** the body is a Problem Details document with the `code`
  `PAYMENT_VALIDATION_FAILED` and a `correlationId`
- **And** nothing is persisted

#### Scenario: Invalid amount

- **Given** a User with a valid API key
- **When** the `amount` is `"0.00"`, negative, above `"9999999.99"`, a string
  that does not match `^\d+\.\d{2}$`, or a JSON number
- **Then** the response status is `422` with a Problem Details document
- **And** nothing is persisted

#### Scenario: Unauthenticated

- **When** the API key is missing or unknown
- **Then** the response status is `401` with a Problem Details document whose
  `code` is `PAYMENT_UNAUTHENTICATED`

#### Scenario: Raw payload rejected

- **When** the request body carries a field with a Pix Payload string
- **Then** the response status is `422`
- **And** the service does not parse the Pix Payload

### Requirement: Idempotent creation

The service SHALL enforce one unique constraint on (Owner, Idempotency Key).
It SHALL store a Request Fingerprint of the body with the idempotency record.
Each User SHALL have a separate Idempotency Key namespace.

#### Scenario: Replay returns the original

- **Given** a Payment that the User created with the Idempotency Key `K` and
  the body `B`
- **When** the same User sends `K` with a body identical to `B`
- **Then** the response status is `200` with the original Payment
- **And** no second Payment or Payment Intent is persisted

#### Scenario: Key reuse with different body

- **Given** a Payment that the User created with the Idempotency Key `K` and
  the body `B`
- **When** the same User sends `K` with a body different from `B`
- **Then** the response status is `409` with a Problem Details document whose
  `code` is `PAYMENT_IDEMPOTENCY_CONFLICT`

#### Scenario: Another User has a separate key namespace

- **Given** a Payment that User A created with the Idempotency Key `K`
- **When** User B sends `K` with any valid body
- **Then** the response status is `201`
- **And** the new Payment belongs to User B

### Requirement: Payment lifecycle states

A Payment SHALL be in exactly one of `created`, `confirmed`, `failed`. Only the
Payment aggregate SHALL authorize a transition. The only transitions SHALL be
`created → confirmed` and `created → failed`. `confirmed` and `failed` SHALL
be Terminal States.

#### Scenario: Terminal states are immutable

- **Given** a Payment in `confirmed` or `failed`
- **When** any further transition is attempted
- **Then** it fails with one stable invalid-transition domain error
- **And** the status does not change

#### Scenario: No other states exist

- **When** a Payment is serialized
- **Then** its `status` is one of `created`, `confirmed`, `failed`
- **And** the contract declares no confirm endpoint and no cancel endpoint

### Requirement: Asynchronous execution

In-process consumers SHALL claim pending Payment Intents with an atomic
conditional update, so that exactly one consumer wins each Payment Intent. The
Claim SHALL commit before the Executor call. The consumer SHALL call the
Executor without a database lock held, and then SHALL persist the Terminal
State through the aggregate. The service SHALL NOT retry a failed Executor call
internally.

Each Executor call SHALL have a timeout. The default timeout SHALL be 30
seconds. When the call fails, raises an error, or times out, the consumer SHALL
set the Payment to `failed` with an internal reason and SHALL consume the
Payment Intent. The internal reason SHALL NOT appear in the Payment response.

#### Scenario: Single winner under competition

- **Given** one pending Payment Intent and two consumers that claim it at the
  same time
- **When** both consumers try to claim it
- **Then** exactly one Claim succeeds
- **And** the Executor is called once

#### Scenario: Executor success

- **Given** a claimed Payment Intent
- **When** the Executor confirms
- **Then** the Payment transitions to `confirmed`

#### Scenario: Executor failure without retry

- **Given** a claimed Payment Intent
- **When** the Executor call fails or raises an error
- **Then** the Payment transitions to `failed` with an internal reason
- **And** the Payment Intent is consumed
- **And** the service does not retry; a retry needs a new creation request

#### Scenario: Executor timeout fails the Payment

- **Given** a claimed Payment Intent and an Executor timeout of 30 seconds
- **When** the Executor does not answer within 30 seconds
- **Then** the Payment transitions to `failed` with an internal reason
- **And** the Payment Intent is consumed
- **And** the Executor is not called again for that Payment

### Requirement: Claim Lease

Each Claim SHALL have a Claim Lease. The default Claim Lease SHALL be 300
seconds, and the deployment configuration MAY change it. The Claim Lease SHALL
be longer than the Executor timeout. The service SHALL NOT start when the
configured Claim Lease is not longer than the configured Executor timeout.

A Claim Lease expires when the current time is at or after the Claim time plus
the Claim Lease.

On each tick, before it claims a new Payment Intent, the consumer SHALL sweep
the claimed Payment Intents whose Claim Lease expired. For each one, the sweep
SHALL set the Payment to `failed`, SHALL consume the Payment Intent, and SHALL
store the internal reason `EXECUTION_LEASE_EXPIRED`. The sweep SHALL NOT call
the Executor and SHALL NOT return the Payment Intent to `pending`.

The consumer SHALL finalize a Payment Intent only when the Payment Intent is
still claimed and its Claim Lease has not expired. The finalization and the
sweep SHALL be conditional updates on the claimed state, so that exactly one of
them wins. When the Claim Lease expired before the Executor result arrived,
the result is late: the service SHALL discard it and SHALL NOT change the
Payment. The service SHALL write one log entry for the discarded result. The
entry SHALL NOT contain a Pix Key, account data, an amount, a description, an
Idempotency Key, an API key, the reason text of the Executor, or an internal
row key.

#### Scenario: Lease expiry fails the Payment

- **Given** a Payment Intent that a consumer claimed
- **And** the consumer stopped before finalization
- **When** the Claim Lease expires and a consumer tick runs
- **Then** the Payment transitions to `failed`
- **And** the Payment Intent is consumed with the internal reason
  `EXECUTION_LEASE_EXPIRED`
- **And** the Executor is not called again for that Payment

#### Scenario: An expired Claim is never re-queued

- **Given** a Payment Intent whose Claim Lease expired
- **When** the sweep handles it
- **Then** the Payment Intent does not return to `pending`
- **And** no consumer can claim it again

#### Scenario: Late Executor result leaves the Terminal State unchanged

- **Given** a Payment that the sweep set to `failed` with the internal reason
  `EXECUTION_LEASE_EXPIRED`
- **When** the Executor result for that Payment arrives later, with
  confirmation or with failure
- **Then** the service discards the result
- **And** the Payment stays `failed`
- **And** the service writes one log entry that contains no Pix Key, no
  account data, no Idempotency Key, and no internal row key

#### Scenario: Claim Lease must be longer than the Executor timeout

- **Given** a configuration with a Claim Lease of 30 seconds and an Executor
  timeout of 30 seconds
- **When** the service starts
- **Then** the service does not start

### Requirement: Executor boundary

Execution SHALL go through an Executor port. The shipped implementation SHALL
be the in-repository fake Executor, Pedro Bank. By default, it SHALL confirm
deterministically. It SHALL support failure injection for tests. It SHALL make
no network call.

#### Scenario: Fake is deterministic

- **When** the fake Executor runs in its default configuration
- **Then** it confirms
- **And** it makes no network call

#### Scenario: Failure injection

- **Given** a fake Executor that is configured to fail with an injected reason
- **When** a consumer executes a Payment Intent
- **Then** the consumer sets the Payment to `failed` with the injected reason

### Requirement: Payment retrieval

The service SHALL expose `GET /payments/{paymentId}`, scoped to the Owner
that the API key identifies. A Payment of another User SHALL be answered as
not found.

#### Scenario: Owner reads own payment

- **Given** a Payment that belongs to the User
- **When** the User sends `GET /payments/{paymentId}`
- **Then** the response status is `200` with the Payment and its current
  `status`

#### Scenario: Other user's payment is invisible

- **Given** a Payment that belongs to a different User
- **When** the User sends `GET /payments/{paymentId}`
- **Then** the response status is `404` with the `code` `PAYMENT_NOT_FOUND`
- **And** the response discloses nothing about the existence of the Payment

#### Scenario: Not cacheable

- **When** the User sends `GET /payments/{paymentId}`
- **Then** the response carries `Cache-Control: no-store`

### Requirement: Payment history

The service SHALL serve the Payment History of the Owner with the HTTP `QUERY`
method (RFC 10008) on `/payments/history`. The contract SHALL declare this
operation as `query`. The request body is optional. When present, it SHALL be a
JSON object with the optional members `limit` and `cursor`.

Results SHALL be newest first, ordered by `createdAt` and then by Payment `id`,
both descending. Pages SHALL use an opaque keyset cursor. The default `limit`
SHALL be 50, and the allowed range SHALL be 1 to 100. A page SHALL contain only
the Payments of the Owner, each with its current `status`. Following the cursor
SHALL stay stable when new Payments are inserted.

The service SHALL NOT serve the history with `POST` or with any other method
that the contract does not declare for the path.

#### Scenario: Default page

- **Given** a User with Payments
- **When** the User sends `QUERY /payments/history` without a body
- **Then** the response status is `200` with `{items, nextCursor}`
- **And** `items` has at most 50 Payments, newest first, each with its
  `status`
- **And** `items` contains only the Payments of the User

#### Scenario: Limit bounds

- **When** `limit` is below 1 or above 100
- **Then** the response status is `422` with the `code`
  `PAYMENT_VALIDATION_FAILED`

#### Scenario: Cursor traversal without duplicates

- **Given** more than one page of Payment History
- **When** the User follows `nextCursor` across the pages
- **Then** no Payment repeats and no Payment is skipped
- **And** the cursor stays stable while new Payments are inserted

#### Scenario: History is served on QUERY

- **Given** a User with a valid API key
- **When** the User sends `QUERY /payments/history` with the body `{"limit": 10}`
- **Then** the response status is `200`
- **And** the response carries `Cache-Control: no-store`
- **And** the contract declares the operation `queryPaymentHistory` under
  `query` on `/payments/history`

#### Scenario: POST on the history path returns 405

- **Given** a User with a valid API key
- **When** the User sends `POST /payments/history`
- **Then** the response status is `405`
- **And** the body is a Problem Details document whose `code` is
  `PAYMENT_METHOD_NOT_ALLOWED`

### Requirement: Money representation

Amounts SHALL be decimal BRL values, serialized as JSON strings that match
`^\d+\.\d{2}$`, with `0 < amount ≤ 9999999.99`. The service SHALL reject a
JSON number, so that binary floating point cannot change the stored value. The
currency SHALL be BRL only.

#### Scenario: Precision preserved

- **When** a Payment is created with the amount `"1234.56"`
- **Then** the service stores it and returns it exactly as `"1234.56"`, with no
  floating-point rounding

### Requirement: Pix identity model

The API key SHALL identify the User (a person with a CPF or a CNPJ). The Payee
SHALL be identified by `payeePixKey`, as normalized data. A Pix Key carries
account data (participant, branch, number, type, the DICT Entry shape) as data
only. There SHALL be no Account entity. The service SHALL NOT perform DICT
operations.

#### Scenario: No DICT surface

- **When** the contract is inspected
- **Then** it declares no key registration, portability, claim, or key
  registry operation

### Requirement: Persistence

The service SHALL use a repository port. The initial store SHALL be SQLite.

- The database SHALL use WAL journal mode, so that readers do not block the
  writer.
- Each connection SHALL set a busy timeout (default 5 seconds), so that a
  short write lock makes a request wait instead of fail.
- No database lock SHALL be held while the Executor runs.
- The service SHALL store `createdAt`, `updatedAt`, and the Claim time as UTC
  RFC 3339 text in one fixed-width form: `YYYY-MM-DDTHH:MM:SS.ffffffZ`, with
  exactly six fractional digits and the `Z` offset. Every stored timestamp
  SHALL have the same length, so that the text order equals the time order.
  The keyset order of Payment History depends on this rule.

#### Scenario: Timestamps sort chronologically as text

- **Given** a Payment created at exactly `2026-11-27T10:00:00Z` and a Payment
  created at `2026-11-27T10:00:00.5Z`
- **When** the service stores both
- **Then** the stored values are `2026-11-27T10:00:00.000000Z` and
  `2026-11-27T10:00:00.500000Z`
- **And** the text order of the stored values equals their time order

#### Scenario: A reader does not block the writer

- **Given** a request that reads the Payment History
- **When** a creation request writes at the same time
- **Then** both requests complete without a database-locked error

### Requirement: Error responses

Every error response SHALL be a Problem Details document with the media type
`application/problem+json`, in the unified platform shape. Its `type` SHALL be
`https://openpix.dev/problems/` followed by the `code` in lower case with `_`
replaced by `-`. Every error response under `/payments` SHALL carry
`Cache-Control: no-store`. The status mapping and the `code` values are:

| Status | `code` | When |
|---|---|---|
| `400` | `PAYMENT_INVALID_REQUEST` | The creation body is missing, is not valid JSON, or is not a JSON object. |
| `401` | `PAYMENT_UNAUTHENTICATED` | The API key is missing or unknown. |
| `404` | `PAYMENT_NOT_FOUND` | The Payment does not exist or belongs to another User. |
| `405` | `PAYMENT_METHOD_NOT_ALLOWED` | The method is not declared for a path under `/payments`. |
| `409` | `PAYMENT_IDEMPOTENCY_CONFLICT` | The Idempotency Key was used with a different body. |
| `422` | `PAYMENT_VALIDATION_FAILED` | A field, the `Idempotency-Key`, or the history query fails validation. A history body that is not valid JSON or not a JSON object is also `422`. |
| `503` | `PAYMENT_NOT_READY` | `GET /ready` when the service is not ready. |

#### Scenario: An error carries the unified shape

- **When** any request under `/payments` fails
- **Then** the body has `type`, `title`, `status`, `detail`, `code`, and
  `correlationId`
- **And** `code` matches `^PAYMENT_[A-Z0-9_]+$`

### Requirement: Operational surface

The service SHALL implement the platform operational surface
(`docs/specs/operational-surface.md`): `GET /health` and `GET /ready` without
credentials, metrics on a separate port, the `X-Correlation-ID` header, W3C
Trace Context, and redaction. The service SHALL be ready only when its
database answers a query and its Payment Intent consumer runs.

When the `X-Correlation-ID` value is invalid, the service SHALL continue with a
generated value. It SHALL NOT answer `400` for it. When `traceparent` is
invalid, the service SHALL start a new trace. It SHALL NOT answer `400` for it.

#### Scenario: Probes respond

- **When** a client sends `GET /health` and `GET /ready` without credentials
- **Then** they answer as the contract declares
- **And** the bodies expose no internals

#### Scenario: Not ready without the database

- **Given** a service whose database does not answer
- **When** a client sends `GET /ready`
- **Then** the response status is `503` with the `code` `PAYMENT_NOT_READY`

#### Scenario: Not ready without the consumer

- **Given** a service whose database answers and whose Payment Intent consumer
  does not run
- **When** a client sends `GET /ready`
- **Then** the response status is `503` with the `code` `PAYMENT_NOT_READY`

### Requirement: Contract parity

The service SHALL publish its OpenAPI description at `GET /openapi.json`. The
published description SHALL be equal, as data, to
`payment-service/contracts/openapi.yaml`. The service SHALL NOT generate the
description from code, and SHALL NOT add, remove, or change any member.

#### Scenario: The published description is the contract

- **Given** a running service
- **When** a client sends `GET /openapi.json`
- **Then** the response status is `200`
- **And** the parsed body is equal to the parsed
  `payment-service/contracts/openapi.yaml`

### Requirement: Financial data hygiene

Every response under `/payments` SHALL carry `Cache-Control: no-store`. No log
entry, metric, or trace span SHALL contain a Pix Key, account data, an
Idempotency Key, a raw payload, an API key, or an internal database
identifier.

#### Scenario: Logs carry no sensitive material

- **When** the service logs any Payment operation
- **Then** the log fields contain no Pix Key, account number, Idempotency Key,
  or raw payload
