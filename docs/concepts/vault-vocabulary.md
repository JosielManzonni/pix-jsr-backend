---
id: concept-vault-vocabulary
title: "Vault Vocabulary: Legacy-to-OKF Mapping and Naming Rules"
type: Concept
status: active
valid_from: 2026-11-27
scope:
  system: pix-jsr-backend
  env: dev
relations: []
tags:
  - vault
  - okf
  - vocabulary
---
# Vault Vocabulary: Legacy-to-OKF Mapping and Naming Rules

## Purpose

The legacy architecture notes used a custom graph schema and ontology. The
vaults now use Akashic OKF v0.2. This node records one mapping from the legacy
relation and status names to OKF v0.2, so that every migration applies the same
mapping. It replaces the legacy graph schema and ontology.

## Relation mapping

| Legacy relation | OKF v0.2 relation | Reason |
|---|---|---|
| `belongs_to` | `depends_on` | The source needs the target to exist. |
| `governs` | `depends_on` | Stated from the governed node to the governing node. |
| `governed_by` | `depends_on` | The governed node depends on its governing decision. |
| `decided_by` | `depends_on` | The node depends on the decision that defines it. |
| `produces_for` | `relates_to` | A non-blocking association between contexts. |
| `observes` | `relates_to` | A non-blocking association. |
| `related_to` | `relates_to` | Same meaning, OKF spelling. |
| `contains` | `relates_to` | Containment is shown by folders, not by edges. |
| `resolves` | `resolves` | Unchanged. |
| `observed_by` | dropped | Inverse of `observes`. The forward edge states it once. |
| `defines` | dropped | Redundant with a forward `depends_on` edge. |

OKF v0.2 accepts only these relation types: `supersedes`, `depends_on`,
`supported_by`, `caused_by`, `relates_to`, `contradicts`, `substantiates`,
`resolves`. State each edge once, in its forward direction. Do not add inverse
edges (lint rule `L011`).

When `governs` is mapped, reverse the edge if necessary so that it goes from the
dependent node to the decision.

## Status mapping

| Legacy status | OKF v0.2 status |
|---|---|
| `accepted` | `active` |
| `superseded` | `superseded` (the successor carries a `supersedes` edge) |

OKF v0.2 accepts only these status values: `active`, `current`, `draft`,
`proposed`, `superseded`, `resolved`, `abandoned`, `inconclusive`, `archived`,
`deprecated`, `stable`.

## Type and field mapping

| Legacy `type` | OKF v0.2 node |
|---|---|
| `context` | `type: Context` in `contexts/` |
| `adr` | `type: Decision`, `artifact: adr` |
| `rfc` | Split into a spec (`type: Architecture`, `artifact: spec`) and an ADR. See the RFC split rule. |
| `brief` | `type: Guide` |
| `index`, `schema` | Dropped. Folders and this node replace them. |

| Legacy field | OKF v0.2 field |
|---|---|
| `created` | `valid_from` |
| `context` | Dropped. The vault shows the owning context. A platform node states it with a `depends_on` edge to the context node. |
| `ontology`, `updated` | Dropped |

## Naming rules

- Contexts: `contexts/ctx-<context>.md`, in the platform vault only.
- ADRs: `adr/NNNN-<slug>.md`. Number the ADRs in each vault independently,
  from `0001`.
- Specs: `specs/<topic>.md`. One behavioral spec per capability.
- Keep existing node IDs when you migrate a node, so that history and links stay
  traceable.

### Node IDs

Two ID schemes exist. Do not rename an ID to make them uniform.

| Vault | Scheme | Examples |
|---|---|---|
| Service vaults | `adr-<context>-NNN` for an ADR, where `NNN` is the file number; `rfc-<context>-NNN` for a spec migrated from an RFC | `adr-payment-002`, `rfc-sdui-001` |
| Platform vault, migrated nodes | The legacy ID | `adr-platform-001`, `rfc-platform-001` |
| Platform vault, nodes created after the migration | `adr-NNNN-<slug>` for an ADR, the file name without `.md`; `spec-<topic>` for a spec | `adr-0002-unified-problem-details`, `spec-operational-surface` |

A context node is `ctx-<context>`. Before you write a `[[wikilink]]` or a
prose reference to another vault, read the `id:` line of the target node. Lint
does not check a prose reference across vaults.

## RFC split rule

The vaults have no RFC node type. Split the content of each legacy RFC into two
nodes:

- The **spec** gets the behavior: SHALL statements and Given/When/Then
  scenarios.
- The **paired ADR** gets the rationale and the rejected alternatives.

Do not state the same content in both nodes.

## Cross-vault rule

A frontmatter relation target must resolve inside the same vault (lint rule
`L004`). A link to a node in a different vault is a prose wikilink or a
context-map entry, never a frontmatter relation.
