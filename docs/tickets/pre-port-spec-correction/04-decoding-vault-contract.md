---
id: ticket-04-decoding-vault-contract
title: "04 — Decoding vault and contract"
type: Architecture
status: resolved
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

**Status:** done

- [x] The vault has `adr/0001-stateless-payload-decoding.md` and `specs/pix-payload-decoding.md`. The legacy `adrs/` and `rfcs/` folders are gone.
- [x] The ADR keeps its decision, consequences, and rejected alternatives. Framework names (`custom_openapi`, `datamodel-code-generator`, `binascii.crc_hqx`, `.venv`) are replaced by the pattern they implemented.
- [x] The spec keeps every OpenSpec scenario and adds scenarios for the length-before-charset precedence, a `0.00` amount being accepted, and each `DECODING_*` code.
- [x] The spec records the CRC vectors `A5C7`, `F1E4`, `90CA`, `B659`, `9182`, and `2D75` with the input each one covers (taken from tag `python-reference-v1`).
- [x] The spec says that `crc_valid` is always `true` on a successful response.
- [x] The contract declares `openapi: 3.2.0`, with every `nullable: true` converted to a type union with `"null"`. The `crc_valid` constant is expressed in JSON Schema 2020-12 form.
- [x] `ProblemDetails` uses the unified shape. `code` is still constrained by `DecodeErrorCode`. The `400`/`422` mapping is unchanged.
- [x] `/health` and `/ready` are declared per the operational-surface spec.
- [x] The service agent guidance names the vault, the glossary, the spec, and the Stage 1 command, and says that the Python code is frozen legacy.
- [x] The Stage 1 test exits 0.

## Verification Evidence

- **Lane**: `decoding-vault-contract` (Herdr worktree lane, session 99061921), lane commit `30bc667`, merged into `docs/akashic-vault-migration` as `9c39dd0`.
- **Command** (lint verdict checked, because `akashic lint` v0.1.0 exits 0 on an invalid vault): `akashic lint --vault decoding-service/docs --strict | grep -q 'valid = true' && uv run scripts/check_contracts.py decoding-service`
- **Output**: `Lint result: valid = true, issues = 0`; `PASSED: 1 service(s): decoding-service`. Re-run by the orchestrator on the lane branch and again after the merge (Stage 2: all four vaults valid, `--all` PASSED).
- **Scope**: lane diff limited to `decoding-service/docs/`, `decoding-service/contracts/openapi.yaml`, `decoding-service/AGENTS.md`; no `*.py` change against `python-reference-v1`.
- **Open questions for maintainers**: the glossary defines EVP as a lowercase UUID, but the frozen code accepts uppercase; the spec records the observed rule ("letter case is not significant"). The 400 on an invalid `X-Correlation-ID` is inferred from the contract, not covered by a frozen test.
- **Verification Gate**: `VERDICT: PASSED`.
