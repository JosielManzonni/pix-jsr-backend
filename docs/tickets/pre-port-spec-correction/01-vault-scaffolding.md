---
id: ticket-01-vault-scaffolding
title: "01 — Vault scaffolding and BACEN relocation"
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
tags:
  - ticket
  - pre-port-spec-correction
---

# 01 — Vault scaffolding and BACEN relocation

**What to build:** The platform vault gets the foundations that every later migration uses. The verbatim BACEN canon moves out of the linted vault to the repository-root reference area, byte-for-byte unchanged, and a guide node inside the vault indexes it under the existing `ref-bacen-pix-dict` identifier. A vocabulary concept node records the mapping from the legacy relation and status names to OKF v0.2, so that later tickets apply one mapping. The documentation agent guidance becomes an OKF guide node that describes the vault workflow, the `akashic lint --strict` gate, the per-context vault topology, and the rule that frontmatter relations never cross vaults. It no longer refers to OpenSpec.

**Blocked by:** None — can start immediately

**Allowed paths:** `reference/bacen/`, `docs/reference/`, `docs/guides/bacen-reference.md`, `docs/concepts/vault-vocabulary.md`, `docs/AGENTS.md`

**Stage 1 test:** `test -f reference/bacen/README.md && test ! -d docs/reference && d=$(mktemp -d) && cp docs/guides/bacen-reference.md docs/concepts/vault-vocabulary.md docs/AGENTS.md "$d"/ && akashic lint --vault "$d" --strict`

**Status:** done

- [x] Every BACEN file (`Resolution-BCB-1.md`, `Manual-Operacional-DICT.md`, `FAQ-Participantes.md`, `API-DICT-spec.json`) is byte-identical to its copy at tag `python-reference-v1`.
- [x] The BACEN index keeps its source, version, and refresh table, and states that the canon must never be edited.
- [x] The BACEN guide node has `id: ref-bacen-pix-dict`, `type: Guide`, and no outgoing relations (the context nodes point to it in ticket 02).
- [x] The vocabulary concept node lists the mapping: `belongs_to`, `governs`, `governed_by`, `decided_by` → `depends_on`; `produces_for`, `observes`, `related_to`, `contains` → `relates_to`; `resolves` unchanged; `observed_by`, `defines` dropped (inverse or redundant); status `accepted` → `active`.
- [x] The vocabulary concept node also states the naming rules (`adr/NNNN-<slug>.md`, `specs/<topic>.md`, per-vault numbering) and the rule that RFC content splits into spec (behavior) and ADR (rationale).
- [x] The documentation agent guidance contains no reference to OpenSpec, `openspec/`, or the knowledge-graph rebuild script.
- [x] All new content is in English and uses the terms of the root context map.
- [x] The Stage 1 test exits 0.

## Verification Evidence

- **Command**: Stage 1 test (above), run from the repository root.
- **Output**: `Lint result: valid = true, issues = 0` (exit 0).
- **Byte identity**: `cmp` against `python-reference-v1:docs/reference/bacen/<file>` reports identical for `Resolution-BCB-1.md`, `Manual-Operacional-DICT.md`, `FAQ-Participantes.md`, `API-DICT-spec.json`.
- **OpenSpec check**: `grep -niE "openspec|build_knowledge_graph"` on the three new nodes returns no match.
- **Verification Gate**: `VERDICT: PASSED`.
