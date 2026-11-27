---
id: guide-docs-agent-guidance
title: "Documentation Agent Guidance"
type: Guide
status: active
valid_from: 2026-11-27
scope:
  system: pix-jsr-backend
  env: dev
relations: []
tags:
  - guide
  - vault
  - agents
---
# Documentation Agent Guidance

## Purpose

This guide tells agents and contributors how to edit the documentation vaults of
this repository.

## Vault topology

There is one Akashic OKF v0.2 vault per bounded context:

| Vault | Owner | Content |
|---|---|---|
| `docs/` | platform | Cross-service decisions, context nodes, concepts, guides, archive, platform specs |
| `sdui-service/docs/` | sdui | SDUI ADRs and specs |
| `decoding-service/docs/` | decoding | Decoding ADRs and specs |
| `payment-service/docs/` | payment | Payment ADRs and specs |

Each vault has `adr/` and `specs/`. The platform vault also has `contexts/`,
`concepts/`, `guides/`, `archive/`, and `tickets/`.

Put a decision in the vault of the context that owns it. Put a decision in the
platform vault only when it applies to more than one service.

The root `CONTEXT-MAP.md` and the `<service>/CONTEXT.md` glossaries are outside
the vaults. Use their terms in every vault node.

## Node rules

- Every Markdown file inside a vault is an OKF node with frontmatter: `id`,
  `title`, `type`, `status`, `valid_from`, `scope`, `relations`, and `tags`.
- Use only the OKF v0.2 relation types and status values. The mapping from the
  legacy names is in the vocabulary concept node
  ([[concept-vault-vocabulary]]).
- Name ADRs `adr/NNNN-<slug>.md` and specs `specs/<topic>.md`.
- Mark a replaced decision `superseded`. Do not delete it. Its successor
  carries a `supersedes` edge.
- Write all vault content in English.
- Describe patterns, not framework mechanisms, so that the content applies to
  any implementation language.
- Diagrams (`diagrams/*.mmd`, `*.excalidraw`, and their PNG renders) are not
  vault nodes, so the lint does not scan them. They follow the same rules:
  English, no framework mechanisms, and agreement with the specs and ADRs.
  When you change a diagram source, render its PNG again.

## Cross-vault rule

A frontmatter relation target must resolve inside the same vault (lint rule
`L004`). Never write a frontmatter relation to a node in a different vault. Use
a prose wikilink or a context-map entry instead. Edges between contexts live on
the platform context nodes.

## Lint gate

Before every commit that changes a vault, run the lint on that vault:

```bash
akashic lint --vault docs --strict
akashic lint --vault sdui-service/docs --strict
akashic lint --vault decoding-service/docs --strict
akashic lint --vault payment-service/docs --strict
```

The lint scans every `.md` file under the vault root. A Markdown file without
OKF frontmatter fails the lint. Keep non-node Markdown outside the vaults.

## External canon

The BACEN Pix/DICT documents are in `reference/bacen/`, outside the vault.
Never edit them. The guide node [[ref-bacen-pix-dict]] indexes them.

## Contracts

Each service owns its OpenAPI contract at `<service>/contracts/openapi.yaml`.
When a decision changes a contract, update the decision node, its relations, and
the contract in the same change.
