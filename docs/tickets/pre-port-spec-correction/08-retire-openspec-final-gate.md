---
id: ticket-08-retire-openspec-final-gate
title: "08 — Retire OpenSpec and run the final gate"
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
    target: ./02-platform-vault-green.md
  - type: depends_on
    target: ./04-decoding-vault-contract.md
  - type: depends_on
    target: ./05-payment-vault-contract.md
  - type: depends_on
    target: ./06-sdui-vault-contract.md
  - type: depends_on
    target: ./07-sdui-fixtures.md
tags:
  - ticket
  - pre-port-spec-correction
---

# 08 — Retire OpenSpec and run the final gate

**What to build:** The repository has one source of truth for the Rust port. The `openspec/` directory is deleted, after a check that every canonical requirement and every kept archive record exists in a vault. The root agent guidance describes the four vaults, the root context map and glossaries, the lint and contract gates, and the freeze of the Python implementation at `python-reference-v1`. It also states that the frozen Python contract-parity tests may fail against the corrected contracts and that no one should update them. The vault index is rebuilt, and its local database stays out of version control. All three test seams pass together.

**Blocked by:** `./02-platform-vault-green.md`, `./04-decoding-vault-contract.md`, `./05-payment-vault-contract.md`, `./06-sdui-vault-contract.md`, `./07-sdui-fixtures.md`

**Allowed paths:** `openspec/`, `AGENTS.md`, `CONTEXT-MAP.md`, `.gitignore`

**Stage 1 test:** `test ! -d openspec && for v in docs sdui-service/docs decoding-service/docs payment-service/docs; do akashic lint --vault "$v" --strict || exit 1; done && uv run scripts/check_contracts.py --all --fixtures && git diff --quiet python-reference-v1 -- '*.py' ':!scripts/'`

**Status:** done

- [x] Before deletion, each OpenSpec requirement heading has a matching requirement in the promoted Decoding or Payment spec.
- [x] `openspec/` no longer exists, and no file in the repository refers to it, except the historical archive nodes and platform ADR 0004.
  - Later note: the pre-commit and CI commit added `.gitleaksignore`, which names one archived `openspec/` path to ignore a reviewed false positive in history. `docs/contexts/ctx-platform.md` links platform ADR 0004 by its node ID, which contains `openspec`. Neither is a live use of the directory.
- [x] The root agent guidance lists the bounded contexts with their vault, glossary, spec, contract, and Stage 1 command, and drops the "unavailable knowledge-graph rebuild" note.
- [x] The root agent guidance states the Python freeze and the expected Python test failures.
- [x] `akashic vault reindex` succeeds, and the local `.akashic/` database is ignored by Git.
- [x] The root context map still matches the glossaries (no term defined in two places with different meanings).
- [x] The Stage 1 test exits 0.

## Verification Evidence

- **Promotion check (before deletion)**: 14 of 15 OpenSpec requirement headings match a requirement heading in the promoted specs exactly (Decoding 3 of 4, Payment 11 of 11). The Decoding requirement "Strict validation with structured errors" was split into "Validation order", "TLV structure", "Charset", "CRC16-CCITT-FALSE", "Mandatory fields", "Field value rules", and "Error responses"; its eight scenarios (CRC mismatch, malformed TLV, missing mandatory field, non-BRL currency, invalid Pix Key, key and location together, neither, empty location) are all present. The kept archive records are the five `Evidence` nodes in `docs/archive/`.
- **References**: `git grep -il openspec` matches only the archive nodes, ADR 0004, `ctx-platform` (a link to ADR 0004), and this initiative's spec and tickets.
- **Index**: `akashic vault reindex` → `nodes_indexed: 28, relations_indexed: 58`; `git check-ignore` confirms `.akashic/vault_index.db` is ignored.
- **Glossaries**: no term is defined twice with different meanings (`Payee` has the same meaning in the Decoding and Payment glossaries); `CONTEXT-MAP.md` needed no change.
- **Command** (the lint verdict is checked, because `akashic lint` v0.1.0 exits 0 on an invalid vault): `test ! -d openspec && for v in docs sdui-service/docs decoding-service/docs payment-service/docs; do akashic lint --vault "$v" --strict | grep -q 'valid = true' || exit 1; done && uv run scripts/check_contracts.py --all --fixtures && git diff --quiet python-reference-v1 -- '*.py' ':!scripts/'`
- **Output**: four × `Lint result: valid = true, issues = 0`; `PASSED: 3 service(s): sdui-service, decoding-service, payment-service`; exit 0.
- **Verification Gate**: `VERDICT: PASSED`.
