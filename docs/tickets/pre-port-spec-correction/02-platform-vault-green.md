---
id: ticket-02-platform-vault-green
title: "02 — Platform vault passes lint"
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
    target: ./01-vault-scaffolding.md
tags:
  - ticket
  - pre-port-spec-correction
---

# 02 — Platform vault passes lint

**What to build:** The whole platform vault passes `akashic lint --strict`. The legacy architecture tree is flattened into the vault folders. The five context nodes keep their IDs, take OKF frontmatter with the ticket 01 mapping, are translated to English, and carry the cross-context edges. The service-local contracts ADR becomes platform ADR 0001. The platform RFC becomes the contract-first boundaries spec, with its rationale moved into ADR 0001. A new ADR 0004 records the retirement of OpenSpec and the multi-context vault topology, and the pre-port spec gains a `depends_on` edge to it. The design, review, and retrospective records of the two archived OpenSpec changes become sanitized `Evidence` nodes. The old graph schema, ontology, index, and generated JSON-LD graph are removed.

**Blocked by:** `./01-vault-scaffolding.md`

**Allowed paths:** `docs/architecture/`, `docs/contexts/`, `docs/adr/`, `docs/specs/`, `docs/archive/`, `docs/guides/`, `docs/concepts/`

**Stage 1 test:** `akashic lint --vault docs --strict && test ! -d docs/architecture`

**Status:** done

- [x] The context nodes `ctx-platform`, `ctx-sdui`, `ctx-decoding`, `ctx-payment`, and `ctx-observability` exist with unchanged IDs. `ctx-payment` and `ctx-decoding` have a `relates_to` edge to `ref-bacen-pix-dict`.
- [x] No frontmatter relation targets a node outside the platform vault. Service ADRs and specs are referenced only as prose wikilinks.
- [x] Context bodies no longer wikilink to RFC or ADR filenames that ticket 03 or the service tickets rename; they point to the service vault by context name.
- [x] Platform ADR 0001 keeps the service-local contract decision with Python/Java wording removed ("shared language-specific models" instead).
- [x] The contract-first boundaries spec states its rules as SHALL statements and has a real purpose section.
- [x] Platform ADR 0004 records the decision (OpenSpec retired, one OKF vault per bounded context, RFCs split into spec and ADR), the alternatives that were considered (single central vault, keeping OpenSpec), and the consequence (no frontmatter edges across vaults).
- [x] The archive keeps one `Evidence` node per kept record (decoding: design, retrospective; payment: design, review, retrospective). Python, FastAPI, pytest, and `datamodel-code-generator` specifics are removed, and the architectural rationale and council review findings are kept.
- [x] The legacy relation `rfc-observability-001` and all wikilinks to missing observability notes are removed. Ticket 03 adds their replacements.
- [x] The pre-port spec has a `depends_on` relation to platform ADR 0004.
- [x] All platform vault content is in English.
- [x] The Stage 1 test exits 0.

## Verification Evidence

- **Command**: `akashic lint --vault docs --strict && test ! -d docs/architecture`
- **Output**: `Lint result: valid = true, issues = 0` (exit 0).
- **Sanitization**: `grep -rniE "python|fastapi|pydantic|pytest|datamodel|openspec/|recipient|payer|caller|/home/"` over `docs/contexts docs/adr docs/specs/contract-first-boundaries.md docs/archive` leaves one intentional hit (ADR 0004 names OpenSpec).
- **Known follow-ups**: root and service `AGENTS.md`, service ADRs/RFCs, and the SDUI medium brief still link to the removed `docs/architecture/` tree; tickets 04–06 and 08 replace them.
- **Verification Gate**: `VERDICT: PASSED`.
