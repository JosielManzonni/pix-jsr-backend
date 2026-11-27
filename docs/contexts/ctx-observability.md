---
id: ctx-observability
title: "Observability Context"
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
  - type: depends_on
    target: adr-0003-shared-operational-surface
  - type: depends_on
    target: spec-operational-surface
  - type: relates_to
    target: ctx-sdui
  - type: relates_to
    target: ctx-decoding
  - type: relates_to
    target: ctx-payment
tags:
  - context
  - observability
  - metrics
  - traces
  - health
---
# Observability

## Responsibility

The Observability context owns the patterns for logs, metrics, traces, and
operational interfaces. It observes the other contexts. It does not take their
business rules or their sensitive data.

Observability never receives Pix Keys, Pix Payloads, account data, or
Idempotency Keys.

## Status

This context is a documented boundary only. No observability service exists.
Each service implements the rules of this context itself.

## Decisions and specs

- [[adr-0003-shared-operational-surface]]: every service exposes the same
  operational surface, and no observability service is created.
- [[spec-operational-surface]]: the liveness and readiness probes, the
  metrics port, the Correlation ID, the W3C Trace Context, and the redaction
  rules.

## Related contexts

- [[ctx-platform]]
- [[ctx-sdui]]
- [[ctx-decoding]]
- [[ctx-payment]]
