---
id: ticket-04-decoding-vault-contract
title: "04 — Decoding vault and contract"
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

# 04 — Decoding vault and contract

**What to build:** A Rust implementer can build the Decoding context from its vault and contract alone. The Decoding vault passes `akashic lint --strict`. It contains ADR 0001 (stateless payload decoding), sanitized of Python specifics and translated to English, and the promoted Pix payload decoding spec. The spec merges the RFC's behavior with the canonical OpenSpec requirements: a real purpose, the ten-step validation order, the 512-character envelope check running before the printable-ASCII check, the intentional amount range (from `0.00`, up to 10 integer digits) that leaves transaction bounds to Payment, the CRC16-CCITT-FALSE parameters and scope with the known-answer vectors, and "Payee" in place of "recipient". The contract moves to OpenAPI 3.2.0 with the unified Problem Details shape and the operational probes.

**Blocked by:** `./03-platform-conventions.md`

**Allowed paths:** `decoding-service/docs/`, `decoding-service/contracts/openapi.yaml`, `decoding-service/AGENTS.md`

**Stage 1 test:** `akashic lint --vault decoding-service/docs --strict && uv run scripts/check_contracts.py decoding-service`

**Status:** ready-for-agent

- [ ] The vault has `adr/0001-stateless-payload-decoding.md` and `specs/pix-payload-decoding.md`. The legacy `adrs/` and `rfcs/` folders are gone.
- [ ] The ADR keeps its decision, consequences, and rejected alternatives. Framework names (`custom_openapi`, `datamodel-code-generator`, `binascii.crc_hqx`, `.venv`) are replaced by the pattern they implemented.
- [ ] The spec keeps every OpenSpec scenario and adds scenarios for the length-before-charset precedence, a `0.00` amount being accepted, and each `DECODING_*` code.
- [ ] The spec records the CRC vectors `A5C7`, `F1E4`, `90CA`, `B659`, `9182`, and `2D75` with the input each one covers (taken from tag `python-reference-v1`).
- [ ] The spec says that `crc_valid` is always `true` on a successful response.
- [ ] The contract declares `openapi: 3.2.0`, with every `nullable: true` converted to a type union with `"null"`. The `crc_valid` constant is expressed in JSON Schema 2020-12 form.
- [ ] `ProblemDetails` uses the unified shape. `code` is still constrained by `DecodeErrorCode`. The `400`/`422` mapping is unchanged.
- [ ] `/health` and `/ready` are declared per the operational-surface spec.
- [ ] The service agent guidance names the vault, the glossary, the spec, and the Stage 1 command, and says that the Python code is frozen legacy.
- [ ] The Stage 1 test exits 0.
