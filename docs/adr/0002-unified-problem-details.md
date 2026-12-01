---
id: adr-0002-unified-problem-details
title: "One Problem Details Shape for All Services"
type: Decision
status: active
valid_from: 2026-11-27
artifact: adr
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: depends_on
    target: ctx-platform
  - type: relates_to
    target: rfc-platform-001
tags:
  - architecture
  - adr
  - platform
  - problem-details
  - errors
---
# ADR 0002: One Problem Details Shape for All Services

## Status

Active.

## Context

Every service returns errors as Problem Details ([[rfc-platform-001]]). But the
three contracts use three different shapes:

- The SDUI contract names the schema `Problem`. It has `instance` and an
  `errors` array, and it constrains `code` with a pattern.
- The Decoding contract names the schema `ProblemDetails`. It has no
  `instance` and no `errors`. It constrains `code` with an enum.
- The Payment contract names the schema `ProblemDetails`. It has no
  `instance` and no `errors`. It does not constrain `code`.

A client that calls more than one service needs one error parser. An
implementation needs one shape to implement once.

## Decision

1. Every contract declares one schema with the name
   `components.schemas.ProblemDetails`. Every error response (`4xx` and `5xx`)
   uses the media type `application/problem+json` and references this schema.
2. The shape is the same in every contract:
   - Required members: `type`, `title`, `status`, `detail`, `code`,
     `correlationId`.
   - Optional members: `instance` and `errors`.
   - Extension members are allowed (`additionalProperties: true`), as RFC 9457
     permits. A response that adds members references `ProblemDetails` through
     `allOf`. Example: the SDUI `426` response adds `minimumSupportedBuild`.
3. `errors` is an array of field-level error objects (`FieldError`). Each
   object has exactly two required members:
   - `field`: the request location that failed. For a header or a parameter,
     it is the name that the contract declares (for example `X-App-Build`).
     For a member of the request body, it is a JSON Pointer (RFC 6901) into
     the body (for example `/amount`).
   - `message`: a short explanation for a developer. It never contains the
     value that failed.
4. Each service constrains `code` to its own values. Only the `code` property
   differs between contracts:

   | Service | Constraint on `code` |
   |---|---|
   | SDUI | `pattern: '^(SDUI\|APP\|CONTEXT)_[A-Z0-9_]+$'` |
   | Decoding | `$ref` to the service enum `DecodeErrorCode` |
   | Payment | `pattern: '^PAYMENT_[A-Z0-9_]+$'` |

5. Each service keeps its existing status mapping and its existing `code`
   values. This decision changes no status code and no `code` value:

   | Service | `400` | `422` |
   |---|---|---|
   | SDUI | A required request header is missing or invalid (`CONTEXT_INVALID_REQUEST`). | Not used. |
   | Decoding | The request body is missing or has an invalid shape (`CONTEXT_INVALID_REQUEST`). | The Pix Payload fails strict validation (`DECODING_*`). |
   | Payment | The creation body is missing, is not valid JSON, or is not a JSON object (`PAYMENT_INVALID_REQUEST`). | A field, the Idempotency Key, or the history query fails validation (`PAYMENT_VALIDATION_FAILED`). |

   The other statuses also stay as they are: SDUI `404`, `406`, `426`, `500`;
   Payment `401`, `404`, `405`, `409`.

The exact schema text that each contract copies is in the
[[spec-operational-surface]] appendix "Shared schemas".

## Rationale

- One shape lets one client parser read every error from every service.
- The `code` values belong to the service that emits them. A service-owned
  constraint keeps the values stable and makes an unknown value visible in
  review.
- The current status mappings are tested behavior. A change to them would
  break clients for no gain in the error shape.
- `field` plus `message` is the shape that the SDUI contract already uses, so
  the change adds no new concept.

## Consequences

### Positive

- One error parser and one error type serve all services.
- A contract checker can verify the shape the same way in every contract.

### Negative

- The Decoding and Payment contracts must add `instance` and `errors`, and the
  SDUI contract must rename `Problem` to `ProblemDetails`.
- The meaning of `400` and `422` still differs between services. A client must
  read `code`, not only the status, to know the failure class.

## Rejected alternatives

### One uniform status rule across services

For example: "`400` for a malformed request, `422` for a well-formed request
that fails a rule". This would make the status meaning the same everywhere. But
it would change the tested mapping of at least one service, and that change
would break existing clients. The stable `code` already gives a uniform,
machine-readable failure class. Rejected.

### One shared `code` enum for the platform

One enum would list every code of every service. But each new code would then
need a platform change, and a service could not own its own error vocabulary.
Rejected.

### Keep a different shape per service

This needs no contract change. But each client then needs one parser per
service, and each implementation needs one error type per service. Rejected.
