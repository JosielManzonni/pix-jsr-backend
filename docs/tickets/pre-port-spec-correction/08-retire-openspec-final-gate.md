---
id: ticket-08-retire-openspec-final-gate
title: "08 — Retire OpenSpec and run the final gate"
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

**Status:** ready-for-agent

- [ ] Before deletion, each OpenSpec requirement heading has a matching requirement in the promoted Decoding or Payment spec.
- [ ] `openspec/` no longer exists, and no file in the repository refers to it, except the historical archive nodes and platform ADR 0004.
- [ ] The root agent guidance lists the bounded contexts with their vault, glossary, spec, contract, and Stage 1 command, and drops the "unavailable knowledge-graph rebuild" note.
- [ ] The root agent guidance states the Python freeze and the expected Python test failures.
- [ ] `akashic vault reindex` succeeds, and the local `.akashic/` database is ignored by Git.
- [ ] The root context map still matches the glossaries (no term defined in two places with different meanings).
- [ ] The Stage 1 test exits 0.
