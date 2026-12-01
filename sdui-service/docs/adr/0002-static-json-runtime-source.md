---
id: adr-sdui-002
title: "Validated Static JSON as the Interim SDUI Source"
type: Decision
status: active
valid_from: 2026-07-29
artifact: adr
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: depends_on
    target: adr-sdui-001
tags:
  - architecture
  - adr
  - sdui
  - json
  - incremental-delivery
---
# ADR 0002: Validated Static JSON as the Interim SDUI Source

## Status

Active, as an interim decision. See "Exit criteria".

## Context

The first milestone must make the contract and the HTTP behavior stable before
it adds a database, schema migrations, and a publication workflow.

## Decision

1. The runtime sources are static JSON documents in the service resources:
   - the Mobile Configuration;
   - the Screen collection;
   - the server-side compatibility policy;
   - the server-side publication metadata, which holds the publication time of
     each document.

   The SDUI mobile contract spec ([[rfc-sdui-001]]), requirement "Published
   resource documents", defines the shape of each document.
2. A resource module reads and locates the documents. It does not depend on
   the HTTP layer.
3. The service validates each document against the contract schemas before it
   builds a response. A document that fails validation is never served.
4. The service derives each entity tag from the representation that it sends,
   not from file metadata.
5. A missing document, invalid JSON, an unknown Screen, and a document that
   fails its schema each map to one Problem Details answer. The SDUI mobile
   contract spec ([[rfc-sdui-001]]) states each status and `code`.
6. The compatibility policy and the publication metadata are never returned as
   a document.

## Consequences

### Positive

- A short local development cycle.
- Readable fixtures under version control.
- Each document is validated before a response uses it.
- No persistence is added before it is necessary.

### Negative

- No transactional publication.
- Each content change needs a deployment.
- No audit trail, no formal rollback, and no concurrency control.
- Cross-document references (for example a Screen `featureId`) need a
  separate pre-publication check.

## Exit criteria

Supersede this ADR when the administration interface and the publication
workflow require any of these:

- drafts;
- immutable revisions;
- rollback;
- a persisted audit trail.

The successor ADR carries a `supersedes` edge to this ADR.
