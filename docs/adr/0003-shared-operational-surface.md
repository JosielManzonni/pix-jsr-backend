---
id: adr-0003-shared-operational-surface
title: "One Operational Surface in Every Service, No Observability Service"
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
    target: adr-0002-unified-problem-details
tags:
  - architecture
  - adr
  - platform
  - observability
  - health
  - tracing
---
# ADR 0003: One Operational Surface in Every Service, No Observability Service

## Status

Active.

## Context

The Observability context owns the patterns for logs, metrics, traces, and
operational interfaces ([[ctx-observability]]). No observability service and
no shared observability library exist.

Today the services differ:

- Only the Payment contract declares `GET /health` and `GET /ready`. The SDUI
  and Decoding contracts declare no probe.
- Only Payment serves metrics, from a separate metrics application.
- All three services accept and echo the `X-Correlation-ID` header. Only SDUI
  declares the W3C Trace Context headers in its contract.
- The older notes linked to an observability RFC and ADR that did not exist.

An operator must probe every service the same way. An implementation needs one
rule set before any shared code exists.

## Decision

1. Every contract declares `GET /health` and `GET /ready` with
   `security: []`. The probe bodies expose no internals: no version, no
   dependency names, no error text. The exact bodies and the readiness meaning
   of each context are in [[spec-operational-surface]].
2. A `503` answer of `GET /ready` is a Problem Details document
   ([[adr-0002-unified-problem-details]]). Each service adds one new `code`
   value for it: `SDUI_NOT_READY`, `DECODING_NOT_READY`, `PAYMENT_NOT_READY`.
   No existing `code` value changes.
3. Each service serves metrics on a separate port. The deployment
   configuration sets the port. No contract declares a metrics path, so
   metrics stay off the public interface.
4. Each service uses the `X-Correlation-ID` header. It echoes a valid client
   value or generates a new one, on every response.
5. Each service continues the W3C Trace Context (`traceparent`, `tracestate`)
   of the request and propagates it on outgoing calls.
6. No log, metric, or trace contains a Pix Payload, a Pix Key, account data,
   an Idempotency Key, an API key, or an internal identifier.
7. No standalone observability service is created. Each service implements
   these rules itself. A later change can move the shared code into a library.

## Rationale

- The same probe paths in every contract let one deployment template probe
  every service.
- A probe that exposes no internals gives an attacker no map of the
  dependencies.
- A `503` that is Problem Details keeps the platform rule "every error
  response is Problem Details" without an exception.
- Metrics on a separate port can be closed at the network level without a
  change to the public contract.
- Rules in each service, without a shared service, add no new runtime
  dependency and no new failure point.

## Consequences

### Positive

- Each context can be probed, traced, and correlated the same way.
- The Payment probes become the model for SDUI and Decoding.

### Negative

- Each service repeats the same middleware until a shared library exists.
- The SDUI and Decoding contracts must add the probe paths, and the Decoding
  `DecodeErrorCode` enum must add `DECODING_NOT_READY`.

## Rejected alternatives

### A standalone observability service

A central service could own health aggregation and telemetry. But no
behavior needs it now, and it would add a runtime dependency to every service.
Rejected.

### Metrics on the public port, declared in each contract

This is simple to deploy. But it puts operational data on the public
interface, and every contract must then document a path that no client uses.
Rejected.

### A plain JSON body for the `503` readiness answer

A body such as `{"status":"not_ready"}` is the smallest answer. But it would
be the only error response that is not Problem Details. Rejected.
