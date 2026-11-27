---
id: rfc-platform-001
title: "Contract-First Service Boundaries"
type: Architecture
status: active
valid_from: 2026-07-29
artifact: spec
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: depends_on
    target: ctx-platform
  - type: depends_on
    target: adr-platform-001
tags:
  - spec
  - platform
  - contract-first
  - openapi
  - bounded-context
---
# Contract-First Service Boundaries

## Purpose

This spec defines how the services of the OpenPix JSR backend expose and
consume each other. Each service publishes its own OpenAPI contract and exposes
only the concepts of the bounded context that it owns. Services integrate only
through versioned contracts. These rules keep each context independent, so that
one service can change, or be rewritten in a different language, without a
hidden effect on another service.

The rationale and the rejected alternatives are in [[adr-platform-001]].

## Scope

These rules apply to every service contract. Each service spec, in the vault of
that service, applies them to its own interface:

- the SDUI vault at `sdui-service/docs/`;
- the Decoding vault at `decoding-service/docs/`;
- the Payment vault at `payment-service/docs/`.

## Requirements

### Requirement: Context ownership

Each service SHALL expose only the concepts of the bounded context that it
owns:

- `sdui-service` SHALL own the Mobile Configuration and Screens.
- `decoding-service` SHALL own Pix Payload interpretation.
- `payment-service` SHALL own the Payment lifecycle.
- The Observability context SHALL own the operational interface conventions.
  No observability service exists.

#### Scenario: A service does not expose another context's state

- **Given** the SDUI contract
- **When** a reviewer reads its schemas
- **Then** no schema carries Payment state or a raw Pix Payload

### Requirement: Service-local contract

Each service SHALL keep its contract at `<service>/contracts/openapi.yaml`.
Each contract SHALL parse, and every `$ref` in it SHALL resolve. Every inline
example SHALL validate against the schema that it illustrates.

#### Scenario: A contract is found at the service path

- **Given** a service directory `<service>`
- **When** a consumer looks for the interface of that service
- **Then** the interface is `<service>/contracts/openapi.yaml`

### Requirement: Integration only through contracts

A service SHALL integrate with another service only through the published
contract of that service. A service SHALL NOT share classes, tables, or internal
models with another service. A service SHALL NOT reference the internal schemas
of another service at runtime.

#### Scenario: Payment does not read Decoding internals

- **Given** a client that decoded a Pix Payload with the Decoding service
- **When** the client creates a Payment
- **Then** the client sends the normalized fields to the Payment contract
- **And** the Payment service does not call the Decoding service

### Requirement: Error responses

Every HTTP error response SHALL be a Problem Details document. It SHALL carry a
stable machine `code` and the effective `correlationId`.

The shared shape is in [[adr-0002-unified-problem-details]].

### Requirement: Correlation and trace context

Each service SHALL accept a client-supplied Correlation ID or generate one, and
SHALL echo it on every response. Each service SHALL propagate W3C Trace Context
across service boundaries.

The detailed rules are in [[spec-operational-surface]].

#### Scenario: Correlation ID is echoed

- **Given** a request with a Correlation ID
- **When** the service responds, with success or with an error
- **Then** the response carries the same Correlation ID

### Requirement: Distinct version concepts

The API version, the contract version, and the content revision SHALL stay
three distinct concepts. A contract SHALL NOT use one of them to mean another.

### Requirement: Compatible evolution

A contract change SHALL be additive, unless the change creates a new public
version. An incompatible change SHALL create a new public version. A new enum
value or a new discriminator value SHALL be treated as a change that an old
client may not recognize. Every consumer SHALL handle unknown enum values,
unknown discriminator values, and unknown extensions without failure.

#### Scenario: An old client receives a new enum value

- **Given** a contract that adds a value to an enum
- **When** an old client receives that value
- **Then** the client does not fail
- **And** the client treats the value as unknown

### Requirement: Untrusted input and sensitive data

A contract SHALL NOT make data trusted. Each service SHALL treat
client-supplied headers as untrusted context. Authentication and authorization
SHALL come from a validated identity. Tokens, Pix Payloads, Pix Keys, and
personal data SHALL NOT appear in logs. Contract examples SHALL NOT contain
real values of these data.

#### Scenario: A client header does not grant access

- **Given** a request with a client-supplied header that names a User
- **When** the request has no validated identity for that User
- **Then** the service does not authorize the request as that User
