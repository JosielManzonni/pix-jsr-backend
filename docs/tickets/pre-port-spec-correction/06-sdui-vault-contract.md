---
id: ticket-06-sdui-vault-contract
title: "06 — SDUI vault and contract"
type: Architecture
status: active
valid_from: 2026-11-27
artifact: ticket
lane_type: docs
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: supported_by
    target: ../../specs/pre-port-spec-correction.md
  - type: depends_on
    target: ./03-platform-conventions.md
tags:
  - ticket
  - pre-port-spec-correction
---

# 06 — SDUI vault and contract

**What to build:** The SDUI context gets a behavioral spec, and its contract promises only what that spec defines. The SDUI vault passes `akashic lint --strict`. It contains ADR 0001 (typed request context extraction) and ADR 0002 (static JSON runtime source), both sanitized of FastAPI and Pydantic and translated to English, plus a new SDUI mobile contract spec. The spec merges the layered compatibility RFC and adds testable rules: `426` with the minimum build from a server-only compatibility policy, checked after header validation and before contract and component checks; Features left out when the client lacks a required Capability, and `feature` Components left out with them; a missing Capability header treated as an empty set; the ETag computed after filtering; `Accept-Language` negotiation with fallback to `pt-BR`; `Last-Modified` from server-side publication time, with `If-Modified-Since` honored only when `If-None-Match` is absent and a malformed date ignored; and the contract served verbatim. The medium brief becomes a guide node with the caveat that the maintainers write publications separately. The contract moves to OpenAPI 3.2.0 with `requiredCapabilities` on `Feature`, the unified Problem Details shape, and the operational probes.

**Blocked by:** `./03-platform-conventions.md`

**Allowed paths:** `sdui-service/docs/`, `sdui-service/contracts/openapi.yaml`, `sdui-service/AGENTS.md`

**Stage 1 test:** `akashic lint --vault sdui-service/docs --strict && uv run scripts/check_contracts.py sdui-service`

**Status:** ready-for-agent

- [ ] The vault has `adr/0001-typed-request-context-extraction.md`, `adr/0002-static-json-runtime-source.md`, `specs/sdui-mobile-contract.md`, and the medium brief guide node. The legacy `adrs/` and `rfcs/` folders are gone, and the Mermaid diagrams stay in place.
- [ ] ADR 0002 keeps its interim status and its exit criteria (supersede when drafts, immutable revisions, rollback, and audit are required).
- [ ] The spec has SHALL statements with Given/When/Then scenarios for: each `400`, `404`, `406`, `426`, and `500` path; the `426`-before-`406` order; Capability filtering of Features and Components; ETag variation by Capability set; `304` by `If-None-Match`; `304` by `If-Modified-Since`; the language fallback with `Content-Language`; and contract parity.
- [ ] The spec states that the compatibility policy and the publication time are server-side data that never appear in a response body.
- [ ] The medium brief keeps no personal filesystem path. It states that publications are written separately and that the vault decisions are their source.
- [ ] The contract declares `openapi: 3.2.0`, with every `nullable: true` converted to a type union with `"null"`. `Feature` has an optional `requiredCapabilities` array that uses the Capability pattern.
- [ ] The trace-context parameter description no longer mentions Python or Java.
- [ ] `Problem` is renamed to the unified `ProblemDetails` shape, keeping `instance`, `errors`, and the `^(SDUI|APP|CONTEXT)_[A-Z0-9_]+$` code pattern. `AppUpdateProblem` extends it.
- [ ] `/health` and `/ready` are declared per the operational-surface spec.
- [ ] The service agent guidance drops "the only implemented service today", names the vault, the glossary, the spec, and the Stage 1 command, and says that the Python code is frozen legacy.
- [ ] The Stage 1 test exits 0.
