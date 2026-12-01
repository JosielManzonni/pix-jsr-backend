---
id: sdui-medium-brief
title: "Medium Brief: SDUI Context"
type: Guide
status: active
valid_from: 2026-11-27
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: depends_on
    target: rfc-sdui-001
  - type: depends_on
    target: adr-sdui-001
  - type: depends_on
    target: adr-sdui-002
tags:
  - guide
  - sdui
  - medium
  - publication
---
# Medium Brief: SDUI Context

## Purpose

This guide lists the articles that the maintainers write about the SDUI
context, and it points to the vault decisions behind each article.

## Caveat

The maintainers write the publications separately, in the
`pix-jsr-publication` repository. The full article text is not in this
repository. This brief is not the source of a publication. The vault decisions
and specs are the source. When an article and a vault node disagree, the vault
node is correct.

To update a published article, update the vault decision or spec first. Then
make the article agree with it.

## Articles

1. **What SDUI is.** The responsibilities of the backend and of the client, an
   analogy with digital wallets, the trade-offs, and when not to use SDUI. The
   article is for a general audience and is not specific to Pix JSR.
2. **Contract-first SDUI backend.** How this service handles its contract, the
   Feature catalog, versioning, and validation before publication.
3. **SDUI compatibility: prevention and reaction.** How the backend prevents
   incompatible Screens through the client headers, and how the Renderer
   reacts to a Component that it does not know, with a safe fallback.

## Sources of each article

- [[rfc-sdui-001]]: the SDUI mobile contract spec (articles 2 and 3).
- [[adr-sdui-001]]: typed request context extraction and layered
  compatibility (articles 2 and 3).
- [[adr-sdui-002]]: validated static JSON as the interim source (article 2).
- The Mermaid and Excalidraw diagrams in `sdui-service/docs/diagrams/`
  (articles 1 and 3). `backend_sdui.png` is a render of
  `00-sdui-responsibility-boundary.mmd`. Edit the `.mmd` source and render the
  PNG again, for example with
  `npx @mermaid-js/mermaid-cli -i 00-sdui-responsibility-boundary.mmd -o backend_sdui.png -b white -s 6`.
- The platform context node of SDUI, `docs/contexts/ctx-sdui.md`, in the
  platform vault.

## Publication art

The illustration `backend_sdui_implementation.png` was removed from this
folder. Its Observability panel showed a service with its own contract
document, which contradicts platform ADR 0003
(`docs/adr/0003-shared-operational-surface.md`): no observability service and
no observability contract exist. The image stays in the git history, at
`python-reference-v1:sdui-service/docs/diagrams/backend_sdui_implementation.png`.
Redraw it from the current diagrams before a publication uses it again.
