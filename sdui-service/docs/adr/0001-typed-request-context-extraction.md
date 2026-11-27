---
id: adr-sdui-001
title: "Typed Request Context Extraction and Layered Compatibility"
type: Decision
status: active
valid_from: 2026-07-29
artifact: adr
scope:
  system: pix-jsr-backend
  env: dev
relations: []
tags:
  - architecture
  - adr
  - sdui
  - request-context
  - headers
  - compatibility
---
# ADR 0001: Typed Request Context Extraction and Layered Compatibility

## Status

Active.

This ADR is the paired decision of the SDUI mobile contract spec
([[rfc-sdui-001]]). The spec holds the behavior. This ADR holds the rationale
and the rejected alternatives. It also holds the rationale of the legacy RFC
"Mobile Context and Layered SDUI Compatibility" (`RFC-SDUI-001`), which the
spec replaces.

## Context

The configuration operation and the Screen operation read the same request
headers: the app identity, the region, the locale, the Capabilities, the
Correlation ID, the trace context, and the cache validators. When each
operation declares and validates these headers itself, the names, the limits,
and the validation rules can drift apart.

The app build, the country, the locale, the product Capabilities, and the
Renderer version also change at different speeds. One header cannot describe
all of them.

## Decision

### Typed request context

1. One extraction step reads, validates, and normalizes the shared headers
   into one immutable, typed Mobile Request Context.
2. A second extraction step extends that context with the SDUI Contract
   Version and the Component version map. Only the Screen operation uses it.
3. Each operation receives the typed context as an input. An operation does not
   read raw headers.
4. Each header has one validation rule. The contract declares each header
   once, as a reusable parameter.
5. A header that fails validation stops the request before the operation runs.
   The answer is one Problem Details `400` document.

### Layered compatibility

1. **Prevention by the server.** The client declares its context in headers.
   The server uses the headers to leave out or reject content that it knows
   the client cannot use.
2. **Self-description of the content.** Each Component carries a non-empty
   `compatibilityVersion` list.
3. **Final decision by the Renderer.** The Renderer checks each
   `(type, version)` pair, applies a fallback, or rejects the Screen when it
   cannot render it safely.
4. **Hard block and soft signal stay separate.** A build below the minimum
   supported build gets a `426` answer. The `compatibility` block of the Mobile
   Configuration stays an "update recommended" signal and never blocks a
   request.
5. **A missing Capability leaves content out.** A Feature that needs a
   Capability that the client did not declare is left out. The request does
   not fail.
6. **Rollout data stays on the server.** The compatibility policy and the
   publication time of each document are server-side data. They never appear
   in a response body.

## Rationale

### Typed context instead of per-operation wrappers

A wrapper around each operation hides the signature of the operation. It also
makes it harder to keep the generated interface description and the
validation in step. Typed extraction keeps the inputs of each operation
visible in its signature, and the extraction rules can be tested alone.

### Two compatibility layers

- The header layer reduces useless responses and lets the server select
  content.
- The `compatibilityVersion` field makes each representation self-describing.
  It protects against a wrong configuration, an old cache entry, or a partial
  rollout.
- Neither layer alone is an absolute guarantee. The Renderer always makes the
  final safe-failure decision.

### Hard block separate from soft signal

A hard block must be deterministic and must not depend on the body that the
client parses. A status code gives that. A soft recommendation must not stop a
supported client, so it stays in the body.

### Filtering instead of rejection for Capabilities

A Screen is still useful without one entry point. When the server leaves out a
Feature that the client cannot use, the client never receives an entry point
that fails. An empty Capability set is the safest default, because it shows
only the content that needs no Capability.

## Consequences

### Positive

- One rule for each header.
- Each operation is focused on its use case.
- The contexts are immutable and can be tested alone.
- The order of failures is deterministic.

### Negative

- The extraction step has many inputs.
- The Mobile Request Context is still untrusted client data. It never
  authorizes anything.
- A change to a shared header affects every operation that uses the context.
- The Component version map is sent in a header. It must have limits on items
  and bytes.

## Rejected alternatives

### App build only

The build number is compact. But the server must then know the full matrix
between each build and each Renderer version. Rejected.

### Component version only in the response

The document stays self-describing. But the server finds the incompatibility
only after it sends a Screen that the client possibly cannot use. Rejected.

### Full Renderer manifest in the request body

A manifest scales to a large Component catalog. But it adds a negotiation call
or a large payload that no client needs yet. Rejected for now. If the catalog
grows to the point where the header limits are a problem, an aggregate
Renderer version or a versioned manifest replaces the enumeration. That change
needs a new decision.

### Reject a request when a Capability is missing

A `406` answer for a missing Capability is explicit. But it blocks a whole
Screen because of one entry point, and the client cannot repair it. Rejected.

## Verification

The SDUI mobile contract spec ([[rfc-sdui-001]]) has the scenarios: one
declaration of each header in the contract, a `400` Problem Details answer for
each invalid header, and the normalization of the Capabilities and the
Component versions.
