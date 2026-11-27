---
id: adr-0004-retire-openspec-vault-topology
title: "Retire OpenSpec and Keep One OKF Vault per Bounded Context"
type: Decision
status: active
valid_from: 2026-11-27
artifact: adr
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: depends_on
    target: ctx-platform
  - type: relates_to
    target: concept-vault-vocabulary
tags:
  - architecture
  - adr
  - vault
  - okf
  - openspec
---
# ADR 0004: Retire OpenSpec and Keep One OKF Vault per Bounded Context

## Status

Active.

## Context

The requirements were in two layers. OpenSpec (`openspec/`) held the
behavioral specs and the change records. `docs/architecture/` held the
architecture notes, with a custom graph schema, an ontology, and a generated
JSON-LD graph. The two layers drifted apart. The generated graph was stale, and
the script that built it did not exist. Several notes linked to documents that
did not exist. Nothing checked the notes automatically.

A port of the backend to a different language needs one corrected source of
truth that a tool can check.

## Decision

1. Retire OpenSpec. Promote each canonical OpenSpec spec into the vault of the
   service that owns it. Keep the design, review, and retrospective records of
   the archived changes as `Evidence` nodes in `docs/archive/`. Drop the
   proposals, plans, task lists, verification records, and the OpenSpec
   configuration.
2. Keep one Akashic OKF v0.2 vault per bounded context: the platform vault at
   `docs/` and one vault per service at `<service>/docs/`. Each vault passes
   `akashic lint --strict`.
3. Split each legacy RFC into two nodes: a spec with the behavior (SHALL
   statements and scenarios), and an ADR with the rationale and the rejected
   alternatives.
4. Replace the legacy graph schema and ontology with one vocabulary node,
   [[concept-vault-vocabulary]]. Delete the generated JSON-LD graph.

## Alternatives considered

### One central vault for all contexts

One vault would let every frontmatter edge resolve. But it would put local
decisions next to platform decisions, so a local decision could look
platform-wide. It would also move each service's decisions away from its code
and its contract. Rejected.

### Keep OpenSpec beside the vault

OpenSpec has a working change workflow. But two spec layers would continue to
drift, and the OpenSpec records mix behavior with process and with
implementation details of one language. Rejected.

## Consequences

### Positive

- One spec layer. Each behavioral spec is next to the ADRs that explain it.
- Each service owns its decisions next to its code and its contract.
- The lint checks frontmatter, IDs, relation targets, and cycles in every vault.

### Negative

- A frontmatter relation cannot cross a vault (lint rule `L004`). A link to a
  node in a different vault is a prose wikilink or a context-map entry.
- Edges between contexts must live on the platform context nodes, where all
  context IDs resolve.
- No generated graph projection exists. A later change must add one if a tool
  needs it.
