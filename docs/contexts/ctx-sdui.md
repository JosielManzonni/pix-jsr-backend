---
id: ctx-sdui
title: "Server-Driven UI Context"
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
tags:
  - context
  - sdui
  - mobile-configuration
  - compatibility
---
# Server-Driven UI

## Responsibility

The SDUI context owns the Mobile Configuration, the evaluated availability of
each Feature, Screen composition, Renderer compatibility, and future
publication. It does not execute Payments. It does not interpret Pix Payloads.

The SDUI context can present a Payment entry point as a Feature. It never
carries Payment state.

## Service vault

The SDUI decisions and specs are in the SDUI vault at `sdui-service/docs/`. The
contract is `sdui-service/contracts/openapi.yaml`.

## Related contexts

- [[ctx-platform]]
- [[ctx-payment]]
- [[ctx-observability]]
