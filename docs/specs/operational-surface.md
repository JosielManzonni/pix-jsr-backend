---
id: spec-operational-surface
title: "Operational Surface: Probes, Correlation, Trace Context, and Redaction"
type: Architecture
status: active
valid_from: 2026-11-27
artifact: spec
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: depends_on
    target: ctx-platform
  - type: depends_on
    target: adr-0003-shared-operational-surface
  - type: depends_on
    target: adr-0002-unified-problem-details
  - type: relates_to
    target: rfc-platform-001
tags:
  - spec
  - platform
  - observability
  - health
  - readiness
  - tracing
  - redaction
---
# Operational Surface: Probes, Correlation, Trace Context, and Redaction

## Purpose

This spec defines the operational interface that every service exposes: the
liveness and readiness probes, the metrics port, the Correlation ID, the W3C
Trace Context, and the redaction of sensitive data. With these rules, an
operator can probe, trace, and correlate every service the same way, and no
telemetry carries sensitive data.

The rationale and the rejected alternatives are in
[[adr-0003-shared-operational-surface]]. The error shape is in
[[adr-0002-unified-problem-details]]. The Observability context
([[ctx-observability]]) owns these patterns. No observability service exists.

## Scope

These rules apply to `sdui-service`, `decoding-service`, and
`payment-service`. Each service contract copies the fragments in the appendix
"Shared contract fragments".

## Requirements

### Requirement: Liveness probe

Each contract SHALL declare `GET /health` with `security: []`. The service
SHALL answer `200` with the body `{"status":"ok"}` and the media type
`application/json` while the process can answer requests. The answer SHALL
NOT depend on a database, a file, or another service. The body SHALL contain
only the `status` member.

#### Scenario: A live service answers the liveness probe

- **Given** a running service
- **When** a client sends `GET /health` without credentials
- **Then** the response status is `200`
- **And** the body is `{"status":"ok"}`

#### Scenario: Liveness does not depend on readiness

- **Given** a running service that is not ready
- **When** a client sends `GET /health`
- **Then** the response status is `200`

### Requirement: Readiness probe

Each contract SHALL declare `GET /ready` with `security: []`. When the service
is ready, it SHALL answer `200` with the body `{"status":"ready"}` and the
media type `application/json`. When the service is not ready, it SHALL answer
`503` with a Problem Details document (`application/problem+json`) whose
`code` is the not-ready code of that service:

| Service | `code` | `type` |
|---|---|---|
| `sdui-service` | `SDUI_NOT_READY` | `https://openpix.dev/problems/sdui-not-ready` |
| `decoding-service` | `DECODING_NOT_READY` | `https://openpix.dev/problems/decoding-not-ready` |
| `payment-service` | `PAYMENT_NOT_READY` | `https://openpix.dev/problems/payment-not-ready` |

The `503` document SHALL use the title `Service not ready` and the detail
`The service cannot serve traffic yet.` It SHALL NOT name a dependency, a file,
a version, or an error message.

#### Scenario: A ready service answers the readiness probe

- **Given** a service that is ready
- **When** a client sends `GET /ready` without credentials
- **Then** the response status is `200`
- **And** the body is `{"status":"ready"}`

#### Scenario: A service that is not ready answers 503

- **Given** a service that is not ready
- **When** a client sends `GET /ready`
- **Then** the response status is `503`
- **And** the body is a Problem Details document with the not-ready `code` of
  that service
- **And** the body names no dependency, file, version, or error message

### Requirement: Readiness meaning per context

Each service SHALL be ready only when it can serve its public operations:

- `sdui-service` SHALL be ready only when both published documents, the
  Mobile Configuration and the Screen collection, load and validate against
  their schemas. When a load or a validation fails, the service SHALL be not
  ready.
- `decoding-service` SHALL be ready when its startup is complete. Decoding has
  no runtime dependency.
- `payment-service` SHALL be ready only when its database answers a query and
  its Payment Intent consumer runs.

#### Scenario: SDUI is not ready when a document is invalid

- **Given** an SDUI service whose Screen collection does not validate against
  the `Screen` schema
- **When** a client sends `GET /ready`
- **Then** the response status is `503`
- **And** the `code` is `SDUI_NOT_READY`

#### Scenario: SDUI is ready when both documents validate

- **Given** an SDUI service whose Mobile Configuration and Screen collection
  load and validate
- **When** a client sends `GET /ready`
- **Then** the response status is `200`

#### Scenario: Decoding is ready after startup

- **Given** a Decoding service that completed its startup
- **When** a client sends `GET /ready`
- **Then** the response status is `200`

#### Scenario: Payment is not ready without its database

- **Given** a Payment service whose database does not answer
- **When** a client sends `GET /ready`
- **Then** the response status is `503`
- **And** the `code` is `PAYMENT_NOT_READY`

#### Scenario: Payment is not ready when the consumer stopped

- **Given** a Payment service whose database answers
- **And** whose Payment Intent consumer does not run
- **When** a client sends `GET /ready`
- **Then** the response status is `503`

### Requirement: Probes need no request context

A probe SHALL NOT require a credential or a request header. A probe SHALL NOT
answer `4xx` because of a request header.

#### Scenario: A probe ignores a header that another operation rejects

- **Given** a request to `GET /health` with an `X-Correlation-ID` value of 200
  characters
- **When** the service answers
- **Then** the response status is `200`
- **And** the `X-Correlation-ID` response header is a generated value

### Requirement: Metrics port

Each service SHALL serve metrics on a separate port that the deployment
configuration sets. No contract SHALL declare a metrics path. The public port
SHALL NOT serve metrics. A metric label SHALL use only bounded values, such as
the HTTP method, the route template, the status code, and the `code` value.

#### Scenario: The public port serves no metrics

- **Given** a running service
- **When** a client sends `GET /metrics` to the public port
- **Then** the response contains no metrics

#### Scenario: A metric label carries no request value

- **Given** a request to `GET /payments/{paymentId}`
- **When** the service records the request metric
- **Then** the labels contain the route template `/payments/{paymentId}`
- **And** the labels do not contain the Payment ID of the request

### Requirement: Correlation ID

Each service SHALL use the `X-Correlation-ID` header. When the request carries
a value of 1 to 128 characters, the service SHALL use that value as the
effective Correlation ID. When the header is absent, empty, or longer than 128
characters, the service SHALL generate a new unique value (for example a
UUID). The service SHALL NOT echo an invalid client value.

The service SHALL return the effective Correlation ID in the `X-Correlation-ID`
response header of every response, including errors and probes. A Problem
Details document SHALL carry the same value in `correlationId`.

When the header value is invalid, the service either continues with a generated
value or rejects the request with its existing `400` mapping. The spec of each
service states which. This spec does not change that mapping.

#### Scenario: A valid Correlation ID is echoed

- **Given** a request with `X-Correlation-ID: 01J3Z2K6F8V5YQ6K7H1P4M8S2A`
- **When** the service answers, with success or with an error
- **Then** the response header `X-Correlation-ID` is `01J3Z2K6F8V5YQ6K7H1P4M8S2A`

#### Scenario: A missing Correlation ID is generated

- **Given** a request without `X-Correlation-ID`
- **When** the service answers
- **Then** the response header `X-Correlation-ID` contains a new value

#### Scenario: An error carries the same Correlation ID in the body

- **Given** a request with `X-Correlation-ID: 01J3Z2K6F8V5YQ6K7H1P4M8S2A`
- **When** the service answers with a Problem Details document
- **Then** the body member `correlationId` is `01J3Z2K6F8V5YQ6K7H1P4M8S2A`
- **And** the response header `X-Correlation-ID` has the same value

#### Scenario: An invalid Correlation ID is not echoed

- **Given** a request with an `X-Correlation-ID` value of 200 characters
- **When** the service answers
- **Then** the response header `X-Correlation-ID` is a generated value
- **And** the response does not contain the client value

### Requirement: W3C Trace Context

Each service SHALL read the W3C Trace Context headers `traceparent` and
`tracestate`. When `traceparent` is valid, the spans of the service SHALL use
its trace ID, and each outgoing call SHALL carry a `traceparent` with the same
trace ID and the `tracestate` unchanged. When `traceparent` is absent or
invalid, the service SHALL start a new trace and SHALL ignore `tracestate`. A
service MAY return a `traceparent` response header.

A `traceparent` is invalid when it does not match
`^[0-9a-f]{2}-[0-9a-f]{32}-[0-9a-f]{16}-[0-9a-f]{2}$`, when its version is
`ff`, or when its trace ID or parent ID is all zeros.

When `traceparent` is invalid, the service either starts a new trace or
rejects the request with its existing `400` mapping. The spec of each service
states which.

#### Scenario: A valid trace is continued

- **Given** a request with
  `traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01`
- **When** the service handles the request and makes an outgoing call
- **Then** the spans of the service use the trace ID
  `4bf92f3577b34da6a3ce929d0e0e4736`
- **And** the outgoing call carries a `traceparent` with the same trace ID

#### Scenario: A missing trace starts a new trace

- **Given** a request without `traceparent`
- **When** the service handles the request
- **Then** the service starts a new trace with a new trace ID

#### Scenario: An all-zero trace ID is not continued

- **Given** a request with
  `traceparent: 00-00000000000000000000000000000000-00f067aa0ba902b7-01`
- **When** the service handles the request without a `400` answer
- **Then** the service starts a new trace
- **And** the service ignores the `tracestate` of the request

### Requirement: Redaction of sensitive data

No log entry, metric, or trace span of any service SHALL contain:

- a Pix Payload;
- a Pix Key;
- account data;
- an Idempotency Key;
- an API key or another credential;
- an internal identifier that the contract does not expose, such as a
  database row key.

A log entry or a span MAY contain the Correlation ID, the HTTP method, the route
template, the status code, the duration, and the `code` value. A log entry or a
span SHALL use the route template, not the request path. An exception message
SHALL NOT be logged when it can contain request data.

#### Scenario: Decoding does not log the Pix Payload

- **Given** a request to decode a Pix Payload that fails the CRC check
- **When** the service writes its logs, metrics, and spans for the request
- **Then** none of them contains the Pix Payload or the Pix Key that it carries

#### Scenario: Payment does not log the Pix Key or the Idempotency Key

- **Given** a request to create a Payment with a Payee Pix Key and an
  Idempotency Key
- **When** the service writes its logs, metrics, and spans for the request
- **Then** none of them contains the Pix Key, the Idempotency Key, or the API
  key

#### Scenario: A log entry uses the route template

- **Given** a request to `GET /payments/{paymentId}` for one Payment
- **When** the service writes the request log entry
- **Then** the entry contains the route template `/payments/{paymentId}`
- **And** the entry does not contain the Payment ID of the request

#### Scenario: An internal identifier does not reach telemetry

- **Given** a Payment Intent that the consumer claims
- **When** the consumer writes its logs and spans
- **Then** none of them contains a database row key that the contract does not
  expose

## Shared contract fragments

Each contract copies these fragments without change, except the parts in
angle brackets. Each contract also declares the tag `Operational` and the
`CorrelationId` response header that it already has:

```yaml
components:
  headers:
    CorrelationId:
      description: Effective correlation identifier used by the service.
      required: true
      schema:
        type: string
```

### Problem Details schemas

The `code` property is the only service-specific part. See
[[adr-0002-unified-problem-details]] for the value of `<CODE-CONSTRAINT>` in
each service.

```yaml
components:
  schemas:
    ProblemDetails:
      type: object
      additionalProperties: true
      required: [type, title, status, detail, code, correlationId]
      description: >
        RFC 9457 Problem Details with a stable machine code and the effective
        Correlation ID (platform ADR 0002).
      properties:
        type:
          type: string
          format: uri
          description: URI that identifies the problem type.
        title:
          type: string
          description: Short summary of the problem type.
        status:
          type: integer
          minimum: 400
          maximum: 599
          description: HTTP status code of this response.
        detail:
          type: string
          description: Explanation of this occurrence. It contains no sensitive data.
        instance:
          type: string
          format: uri-reference
          description: URI reference that identifies this occurrence.
        code:
          <CODE-CONSTRAINT>
          description: Stable machine code that identifies the failure class.
        correlationId:
          type: string
          minLength: 1
          maxLength: 128
          description: Effective Correlation ID of this request.
        errors:
          type: array
          description: Field-level errors, when the service reports them.
          items:
            $ref: '#/components/schemas/FieldError'

    FieldError:
      type: object
      additionalProperties: false
      required: [field, message]
      description: >
        One field-level error. `field` is a header or parameter name, or a
        JSON Pointer (RFC 6901) into the request body.
      properties:
        field:
          type: string
          minLength: 1
        message:
          type: string
          minLength: 1
```

`<CODE-CONSTRAINT>` per service:

```yaml
# sdui-service
          type: string
          pattern: '^(SDUI|APP|CONTEXT)_[A-Z0-9_]+$'
# decoding-service (add DECODING_NOT_READY to the DecodeErrorCode enum)
          $ref: '#/components/schemas/DecodeErrorCode'
# payment-service
          type: string
          pattern: '^PAYMENT_[A-Z0-9_]+$'
```

### Probe paths, schemas, and response

Replace `<service>` with `sdui`, `decoding`, or `payment`, and `<PREFIX>` with
`SDUI`, `DECODING`, or `PAYMENT`.

```yaml
paths:
  /health:
    get:
      tags: [Operational]
      summary: Liveness probe
      description: Answers 200 while the process can answer requests. Exposes no internals.
      operationId: healthCheck
      security: []
      responses:
        '200':
          description: The service process is alive.
          headers:
            X-Correlation-ID:
              $ref: '#/components/headers/CorrelationId'
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/HealthStatus'
              example:
                status: ok

  /ready:
    get:
      tags: [Operational]
      summary: Readiness probe
      description: Answers 200 when the service can serve traffic and 503 when it cannot. Exposes no internals.
      operationId: readinessCheck
      security: []
      responses:
        '200':
          description: The service is ready to serve traffic.
          headers:
            X-Correlation-ID:
              $ref: '#/components/headers/CorrelationId'
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ReadinessStatus'
              example:
                status: ready
        '503':
          $ref: '#/components/responses/NotReady'

components:
  responses:
    NotReady:
      description: The service cannot serve traffic yet. Exposes no internals.
      headers:
        X-Correlation-ID:
          $ref: '#/components/headers/CorrelationId'
      content:
        application/problem+json:
          schema:
            $ref: '#/components/schemas/ProblemDetails'
          example:
            type: https://openpix.dev/problems/<service>-not-ready
            title: Service not ready
            status: 503
            detail: The service cannot serve traffic yet.
            code: <PREFIX>_NOT_READY
            correlationId: 01J3Z2K6F8V5YQ6K7H1P4M8S2A

  schemas:
    HealthStatus:
      type: object
      additionalProperties: false
      required: [status]
      properties:
        status:
          type: string
          enum: [ok]

    ReadinessStatus:
      type: object
      additionalProperties: false
      required: [status]
      properties:
        status:
          type: string
          enum: [ready]
```
