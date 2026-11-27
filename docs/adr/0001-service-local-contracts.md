---
id: adr-platform-001
title: "Keep OpenAPI Contracts with the Owning Service"
type: Decision
status: active
valid_from: 2026-07-29
artifact: adr
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: depends_on
    target: ctx-platform
tags:
  - architecture
  - adr
  - platform
  - openapi
  - ownership
---
# ADR 0001: Keep OpenAPI Contracts with the Owning Service

## Status

Active.

## Context

The backend is a monorepo. Each service has its own owner, and the services
can use different implementation languages. A central contract would suggest
central ownership and coordinated releases.

One repository makes the start of a project easy. It also makes silent
coupling easy. Without explicit boundaries, SDUI can start to carry Payment
state, Decoding can start to create Payments, and Observability can become a
store of business data.

## Decision

Each service keeps its contract at `<service>/contracts/openapi.yaml`. A
service can repeat a cross-cutting concept in its own contract. A later change
can publish such concepts as governance artifacts. No service references the
internal schemas of another service at runtime.

The behavior that follows from this decision is in [[rfc-platform-001]].

## Rationale

- A contract that only its owner changes cannot look like a coordinated
  release of the whole platform.
- Coupling through contracts is visible and versioned. Coupling through shared
  code moves into the build and the runtime, where it is hidden.

## Consequences

### Positive

- Ownership and review follow the deployable unit.
- Each pipeline validates only its own contract.
- Services can evolve without shared code.
- Discovery stays possible through the platform vault and the context map.

### Negative

- Cross-cutting conventions can drift apart.
- Broad changes need lint and governance automation.
- Consumers must state which contract they use.

### Follow-up work

- Add consumer contract tests.
- Publish versioned contract artifacts if the services move to more than one
  repository.

## Rejected alternatives

### One central `backend-openapi.yaml`

It makes the first discovery easy. But it hides ownership, and a local change
looks like a coordinated release of the whole platform.

### Shared language-specific models as the contract source

It reduces visible duplication. But it moves the coupling into the build and
the runtime. It also does not work well when the services use different
implementation languages.

### A contract generated only from the runtime

A generated contract has no contract-first review. The runtime then defines the
interface, and consumers see changes only after they ship.
