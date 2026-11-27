---
id: ctx-platform
title: "Platform and Contract Governance Context"
type: Context
status: active
valid_from: 2026-07-29
scope:
  system: pix-jsr-backend
  env: dev
relations: []
tags:
  - context
  - platform
  - contracts
  - governance
---
# Platform and Contract Governance

## Responsibility

The platform context owns the rules that apply to more than one service:
service boundaries, HTTP conventions, correlation, tracing, versioning, and
contract quality. It owns no SDUI, Decoding, or Payment rules.

The other contexts depend on this context. Their context nodes state that edge.

## Decisions and specs

- [[adr-platform-001]]: each service keeps its own OpenAPI contract.
- [[rfc-platform-001]]: the contract-first boundary rules.
- [[adr-0002-unified-problem-details]]: one Problem Details shape for all
  services.
- [[adr-0003-shared-operational-surface]]: one operational surface in every
  service.
- [[spec-operational-surface]]: the probe, correlation, trace context, and
  redaction rules.
- [[adr-0004-retire-openspec-vault-topology]]: one OKF vault per bounded
  context.

## Related contexts

- [[ctx-sdui]]
- [[ctx-decoding]]
- [[ctx-payment]]
- [[ctx-observability]]
