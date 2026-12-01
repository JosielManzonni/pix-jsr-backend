---
id: rfc-sdui-001
title: "SDUI Mobile Contract"
type: Architecture
status: active
valid_from: 2026-07-29
artifact: spec
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: depends_on
    target: adr-sdui-001
  - type: relates_to
    target: adr-sdui-002
tags:
  - spec
  - sdui
  - mobile-context
  - compatibility
  - renderer
  - caching
---
# SDUI Mobile Contract

## Purpose

This spec defines the behavior of the SDUI service toward a mobile Renderer. It
states how the service validates the Mobile Request Context, how it blocks an
unsupported build, how it leaves out content that the client cannot use, how it
negotiates the language, and how it answers conditional requests. With these
rules, the server prevents most incompatible content, and the Renderer keeps
the final safe-failure decision.

The rationale and the rejected alternatives are in [[adr-sdui-001]]. The
interim runtime source is in [[adr-sdui-002]]. This spec replaces the legacy
RFC "Mobile Context and Layered SDUI Compatibility" and keeps its identifier.

The contract is `sdui-service/contracts/openapi.yaml`. The glossary is
`sdui-service/CONTEXT.md`.

These platform rules also apply. They are in the platform vault:

- platform ADR 0002, `docs/adr/0002-unified-problem-details.md` (the Problem
  Details shape);
- platform ADR 0003, `docs/adr/0003-shared-operational-surface.md`, and the
  platform spec `docs/specs/operational-surface.md` (probes, Correlation ID,
  trace context, redaction).

## Scope

This spec covers these operations:

- `GET /mobile/v1/configuration` (the configuration operation);
- `GET /mobile/v1/screens/{screenId}` (the Screen operation);
- `GET /health` and `GET /ready` (the probes);
- the publication of the contract.

Both mobile operations are read-only. They need no credential.

## Definitions

- **Compatibility policy**: server-side data that gives, for each platform,
  the minimum supported build (`minimumSupportedBuild`), and optionally the
  minimum supported version (`minimumSupportedVersion`) and the store URL
  (`storeUrl`).
- **Publication time**: server-side data that gives the time at which the
  Mobile Configuration and each Screen were published.
- **Supported locales**: the locales for which the published documents have
  content. This version supports only `pt-BR`. The default locale is `pt-BR`.
- **Declared Capability set**: the set of Capability names in the
  `X-App-Capabilities` header.

### Baseline request

The scenarios use this baseline request. A scenario states only the headers
that differ from it.

| Header | Value |
|---|---|
| `X-App-Platform` | `android` |
| `X-App-Version` | `1.4.2` |
| `X-App-Build` | `10402` |
| `X-App-Package` | `com.openpix.jsr` |
| `X-Country-Code` | `BR` |
| `Accept-Language` | `pt-BR` |
| `X-SDUI-Contract-Version` (Screen operation only) | `1` |
| `X-SDUI-Component-Versions` (Screen operation only) | `text=1,spacer=1,feature=1` |

Unless a scenario states otherwise, the compatibility policy for `android` has
`minimumSupportedBuild: 10000`, and the published Screen `pix_home` has
Contract Version `1`.

## Requirements

### Requirement: Evaluation order

The service SHALL evaluate a mobile request in this order. The first step that
fails gives the answer:

1. Header and path validation: `400`.
2. Compatibility policy check: `426`.
3. Document loading and validation: `404` or `500`.
4. Contract Version check (Screen operation only): `406`.
5. Capability filtering of Features and Components.
6. Component compatibility check (Screen operation only): `406`.
7. Language negotiation, entity tag, and `Last-Modified`.
8. Conditional request evaluation: `304`.
9. The representation: `200`.

#### Scenario: An invalid header wins over an unsupported build

- **Given** the baseline request with `X-App-Build: 9000` and
  `X-Country-Code: US`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `400`
- **And** the `code` is `CONTEXT_INVALID_REQUEST`

#### Scenario: An unsupported build wins over an unsupported contract

- **Given** the baseline request with `X-App-Build: 9000` and
  `X-SDUI-Contract-Version: 1`
- **And** the Screen `pix_home` has Contract Version `2`
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `426`
- **And** the `code` is `APP_UPDATE_REQUIRED`

#### Scenario: An unsupported build wins over an unsupported Component

- **Given** the baseline request with `X-App-Build: 9000` and
  `X-SDUI-Component-Versions: spacer=1,feature=1`
- **And** the Screen `pix_home` has a `text` Component
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `426`

#### Scenario: An unsupported build wins over an unknown Screen

- **Given** the baseline request with `X-App-Build: 9000`
- **When** the client sends `GET /mobile/v1/screens/unknown_screen`
- **Then** the response status is `426`

#### Scenario: A failure wins over a matching validator

- **Given** a client that has the current entity tag of the Screen `pix_home`
- **And** the baseline request with that tag in `If-None-Match` and
  `X-SDUI-Component-Versions: spacer=1,feature=1`
- **And** the Screen `pix_home` has a `text` Component
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `406`

### Requirement: Problem Details answers

Every `4xx` and `5xx` answer SHALL be a Problem Details document with the media
type `application/problem+json`, as platform ADR 0002 defines. In each
document:

- `type` SHALL be `https://openpix.dev/problems/` followed by the `code` in
  lower case, with each `_` replaced by `-`;
- `instance` SHALL be the request path;
- `correlationId` SHALL be the effective Correlation ID;
- `code` SHALL match `^(SDUI|APP|CONTEXT)_[A-Z0-9_]+$`;
- `detail` SHALL NOT contain a header value, a file name, a file path, or an
  exception message.

The `X-Correlation-ID` response header SHALL carry the same value as
`correlationId`.

| Status | `code` | `title` |
|---|---|---|
| `400` | `CONTEXT_INVALID_REQUEST` | `Invalid request context` |
| `404` | `SDUI_CONFIGURATION_NOT_FOUND` | `Configuration not found` |
| `404` | `SDUI_SCREEN_NOT_FOUND` | `Screen not found` |
| `406` | `SDUI_UNSUPPORTED_CONTRACT` | `Unsupported SDUI contract` |
| `406` | `SDUI_UNSUPPORTED_COMPONENT` | `Unsupported SDUI component` |
| `426` | `APP_UPDATE_REQUIRED` | `Application update required` |
| `500` | `SDUI_INVALID_CONFIGURATION` | `Invalid configuration resource` |
| `500` | `SDUI_INVALID_SCREEN` | `Invalid screen resource` |
| `500` | `SDUI_INTERNAL_ERROR` | `Internal server error` |
| `503` | `SDUI_NOT_READY` | `Service not ready` (readiness probe only) |

#### Scenario: A Problem Details document carries the request path and type

- **Given** the baseline request with `X-Correlation-ID: 01J3Z2K6F8V5YQ6K7H1P4M8S2A`
- **When** the client sends `GET /mobile/v1/screens/unknown_screen`
- **Then** the response status is `404`
- **And** the media type is `application/problem+json`
- **And** `type` is `https://openpix.dev/problems/sdui-screen-not-found`
- **And** `instance` is `/mobile/v1/screens/unknown_screen`
- **And** `correlationId` is `01J3Z2K6F8V5YQ6K7H1P4M8S2A`
- **And** the response header `X-Correlation-ID` is `01J3Z2K6F8V5YQ6K7H1P4M8S2A`

### Requirement: Header and path validation

The service SHALL validate each header and the `screenId` path parameter
against the schema that the contract declares for it. When a required header is
missing, or when a header or the path parameter does not match its schema, the
service SHALL answer `400` with the `code` `CONTEXT_INVALID_REQUEST`.

- The required headers of both operations are `X-App-Platform`,
  `X-App-Version`, `X-App-Build`, `X-App-Package`, `X-Country-Code`, and
  `Accept-Language`.
- The Screen operation also requires `X-SDUI-Contract-Version` and
  `X-SDUI-Component-Versions`.
- The optional headers `X-App-Distribution`, `X-Time-Zone`,
  `X-Currency-Code`, `X-App-Capabilities`, `X-Correlation-ID`, `X-Request-ID`,
  `traceparent`, `tracestate`, and `If-None-Match` are validated only when they
  are present.
- `If-Modified-Since` is never a reason for `400`. See "Conditional request by
  date".

The `400` document SHALL have one `errors` entry for each header or parameter
that failed. The `field` of an entry SHALL be the header name or the parameter
name that the contract declares. The `message` SHALL NOT contain the value that
failed. The `detail` SHALL name the failed headers and parameters, and SHALL NOT
contain their values.

An unsupported platform, country, or currency is a header that does not match
its schema, so it gets `400`, not `406`.

#### Scenario: A missing required header

- **Given** the baseline request without `X-App-Build`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `400`
- **And** the `code` is `CONTEXT_INVALID_REQUEST`
- **And** `errors` contains an entry with `field` `X-App-Build`

#### Scenario: An invalid header format

- **Given** the baseline request with `X-App-Version: version-one`
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `400`
- **And** the `code` is `CONTEXT_INVALID_REQUEST`
- **And** no `errors` entry and no `detail` contains `version-one`

#### Scenario: An unsupported platform

- **Given** the baseline request with `X-App-Platform: ios`
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `400`
- **And** the `code` is `CONTEXT_INVALID_REQUEST`

#### Scenario: An unsupported country

- **Given** the baseline request with `X-Country-Code: US`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `400`

#### Scenario: An invalid Capability list

- **Given** the baseline request with `X-App-Capabilities: pix_qr`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `400`
- **And** `errors` contains an entry with `field` `X-App-Capabilities`

#### Scenario: An invalid Component version map

- **Given** the baseline request with `X-SDUI-Component-Versions: text:1`
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `400`

#### Scenario: A missing SDUI header on the Screen operation

- **Given** the baseline request without `X-SDUI-Contract-Version`
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `400`

#### Scenario: An invalid Screen identifier

- **Given** the baseline request
- **When** the client sends `GET /mobile/v1/screens/Pix-Home`
- **Then** the response status is `400`
- **And** `errors` contains an entry with `field` `screenId`

### Requirement: Correlation ID and trace context

The service SHALL apply the platform Correlation ID and trace context rules,
with these SDUI choices:

- A valid `X-Correlation-ID` (1 to 128 characters) SHALL be the effective
  Correlation ID. When the header is absent, the service SHALL generate a new
  value.
- An `X-Correlation-ID` that is empty or longer than 128 characters SHALL get
  `400` with the `code` `CONTEXT_INVALID_REQUEST`. The `400` answer SHALL carry
  a generated Correlation ID and SHALL NOT echo the client value.
- A `traceparent` that does not match the contract pattern SHALL get `400`.
- A `traceparent` that matches the pattern but has the version `ff`, or an
  all-zero trace ID or parent ID, SHALL NOT get `400`. The service SHALL start a
  new trace and SHALL ignore `tracestate`.

#### Scenario: A missing Correlation ID is generated

- **Given** the baseline request without `X-Correlation-ID`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `200`
- **And** the response header `X-Correlation-ID` contains a new value

#### Scenario: A Correlation ID that is too long is rejected and not echoed

- **Given** the baseline request with an `X-Correlation-ID` value of 200
  characters
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `400`
- **And** the response header `X-Correlation-ID` is a generated value
- **And** the response does not contain the client value

#### Scenario: A malformed traceparent is rejected

- **Given** the baseline request with `traceparent: not-a-trace`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `400`
- **And** the `code` is `CONTEXT_INVALID_REQUEST`

#### Scenario: An all-zero trace ID starts a new trace

- **Given** the baseline request with
  `traceparent: 00-00000000000000000000000000000000-00f067aa0ba902b7-01`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `200`
- **And** the service starts a new trace

### Requirement: Compatibility policy check

The service SHALL read the compatibility policy entry for the value of
`X-App-Platform`. When the entry exists and `X-App-Build` is lower than its
`minimumSupportedBuild`, the service SHALL answer `426` with the `code`
`APP_UPDATE_REQUIRED` on both mobile operations. The `426` document SHALL
extend Problem Details with:

- `minimumSupportedBuild` (required): the value from the policy;
- `minimumSupportedVersion` (optional): the value from the policy, when the
  policy has one;
- `storeUrl` (optional): the value from the policy, when the policy has one.

When `X-App-Build` is equal to or higher than `minimumSupportedBuild`, or when
the policy has no entry for the platform, the service SHALL NOT answer `426`.

The service SHALL check the policy after header validation and before it loads
any document.

#### Scenario: A build below the minimum gets 426

- **Given** the compatibility policy for `android` with
  `minimumSupportedBuild: 10000`, `minimumSupportedVersion: 1.3.0`, and a
  `storeUrl`
- **And** the baseline request with `X-App-Build: 9999`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `426`
- **And** the `code` is `APP_UPDATE_REQUIRED`
- **And** `type` is `https://openpix.dev/problems/app-update-required`
- **And** `minimumSupportedBuild` is `10000`
- **And** `minimumSupportedVersion` is `1.3.0`
- **And** `storeUrl` is the store URL from the policy

#### Scenario: A build equal to the minimum is served

- **Given** the compatibility policy for `android` with
  `minimumSupportedBuild: 10000`
- **And** the baseline request with `X-App-Build: 10000`
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `200`

#### Scenario: A platform without a policy entry is not blocked

- **Given** a compatibility policy without an entry for `android`
- **And** the baseline request with `X-App-Build: 1`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `200`

### Requirement: Soft compatibility signal

The optional `compatibility` block of the Mobile Configuration SHALL stay a
soft "update recommended" signal. Its content SHALL NOT change the status of a
response. Only the compatibility policy check can block a build.

#### Scenario: An update recommendation does not block

- **Given** a Mobile Configuration whose `compatibility.status` is
  `UPDATE_RECOMMENDED` and whose `compatibility.minimumRecommendedBuild` is
  `20000`
- **And** the baseline request with `X-App-Build: 10402`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `200`
- **And** the body contains the `compatibility` block

### Requirement: Server-side data stays on the server

The compatibility policy and the publication time are server-side data. No
response body SHALL contain the compatibility policy as a document, a
`publishedAt` member, or an internal rollout rule. The only policy values that
a response body MAY contain are `minimumSupportedBuild`,
`minimumSupportedVersion`, and `storeUrl` in a `426` document. The publication
time reaches the client only through the `Last-Modified` header.

#### Scenario: A representation carries no server-side data

- **Given** the baseline request
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `200`
- **And** the body contains no `publishedAt` member
- **And** the body contains no `minimumSupportedBuild` member

### Requirement: Published resource documents

The service SHALL read four published resource documents. Each document is a
JSON object with these members:

- **Mobile Configuration**: one `AppConfiguration` document, as the contract
  defines it.
- **Screen collection**: `contractVersion` (required, integer, at least `1`)
  and `screens` (required, array). Each item of `screens` is a Screen without
  its `contractVersion` member. The service SHALL copy the collection
  `contractVersion` onto each Screen before it validates the Screen against
  `Screen`. The service SHALL find a Screen by its `id`.
- **Compatibility policy**: `platforms` (required, object). Each key of
  `platforms` is an `X-App-Platform` value. Each value is an object with
  `minimumSupportedBuild` (required, integer, at least `1`),
  `minimumSupportedVersion` (optional, string), and `storeUrl` (optional,
  absolute URI).
- **Publication time**: `configuration` (required, object) with `publishedAt`,
  and `screens` (required, object). Each key of `screens` is a Screen `id`, and
  each value is an object with `publishedAt`. Each `publishedAt` is an RFC 3339
  date-time in UTC. Every Screen in the Screen collection SHALL have an entry.

A Screen collection that does not have this shape is an invalid Screen. A
compatibility policy or a publication time that does not have this shape is
invalid. The answers for these failures are in "Document loading and
validation".

#### Scenario: A Screen takes the Contract Version of its collection

- **Given** a Screen collection with `contractVersion: 1` and the Screen
  `pix_home` without a `contractVersion` member
- **When** the client sends `GET /mobile/v1/screens/pix_home` with the
  baseline request
- **Then** the response status is `200`
- **And** the body `contractVersion` is `1`

#### Scenario: A Screen collection without a screens array

- **Given** a Screen collection whose `screens` member is not an array
- **When** the client sends `GET /mobile/v1/screens/pix_home` with the
  baseline request
- **Then** the response status is `500`
- **And** the `code` is `SDUI_INVALID_SCREEN`

#### Scenario: A policy entry without a minimum build

- **Given** a compatibility policy whose `android` entry has no
  `minimumSupportedBuild` member
- **When** the client sends `GET /mobile/v1/configuration` with the baseline
  request
- **Then** the response status is `500`
- **And** the `code` is `SDUI_INTERNAL_ERROR`

#### Scenario: A Screen without a publication time

- **Given** a publication time without an entry for the Screen `pix_home`
- **When** the client sends `GET /mobile/v1/screens/pix_home` with the
  baseline request
- **Then** the response status is `500`
- **And** the `code` is `SDUI_INTERNAL_ERROR`

### Requirement: Document loading and validation

The service SHALL validate each published document against its contract
schema: the Mobile Configuration against `AppConfiguration`, and each Screen
against `Screen`. Every `featureId` in a Screen SHALL resolve to a Feature `id`
in the Mobile Configuration. A Screen with an unresolved `featureId` is an
invalid Screen.

- When the Mobile Configuration is not published, the configuration operation
  SHALL answer `404` with `SDUI_CONFIGURATION_NOT_FOUND` and the detail
  `No published mobile configuration is available.`
- When the requested Screen does not exist, the Screen operation SHALL answer
  `404` with `SDUI_SCREEN_NOT_FOUND` and the detail
  `The requested screen does not exist.`
- When no Screen collection is published, the Screen operation SHALL answer
  `404` with `SDUI_SCREEN_NOT_FOUND` and the detail
  `No published screen collection is available.`
- When the Mobile Configuration cannot be parsed or fails its schema, the
  service SHALL answer `500` with `SDUI_INVALID_CONFIGURATION` and the detail
  `The published configuration resource is invalid.` The Screen operation
  needs the Mobile Configuration for Capability filtering. On the Screen
  operation, a Mobile Configuration that is missing or invalid SHALL also get
  this `500` answer.
- When the Screen collection or the requested Screen cannot be parsed, fails
  its schema, or has an unresolved `featureId`, the Screen operation SHALL
  answer `500` with `SDUI_INVALID_SCREEN` and the detail
  `The published screen resource is invalid.`
- When the compatibility policy or the publication time cannot be loaded or is
  invalid, or when another unexpected failure occurs, the service SHALL answer
  `500` with `SDUI_INTERNAL_ERROR` and the detail
  `An unexpected error occurred.`

#### Scenario: The configuration is not published

- **Given** no published Mobile Configuration
- **When** the client sends `GET /mobile/v1/configuration` with the baseline
  request
- **Then** the response status is `404`
- **And** the `code` is `SDUI_CONFIGURATION_NOT_FOUND`
- **And** the `detail` names no file

#### Scenario: The Screen does not exist

- **Given** a Screen collection without the Screen `unknown_screen`
- **When** the client sends `GET /mobile/v1/screens/unknown_screen` with the
  baseline request
- **Then** the response status is `404`
- **And** the `code` is `SDUI_SCREEN_NOT_FOUND`

#### Scenario: No Screen collection is published

- **Given** no published Screen collection
- **When** the client sends `GET /mobile/v1/screens/pix_home` with the baseline
  request
- **Then** the response status is `404`
- **And** the `code` is `SDUI_SCREEN_NOT_FOUND`

#### Scenario: The configuration is invalid

- **Given** a published Mobile Configuration that does not validate against
  `AppConfiguration`
- **When** the client sends `GET /mobile/v1/configuration` with the baseline
  request
- **Then** the response status is `500`
- **And** the `code` is `SDUI_INVALID_CONFIGURATION`
- **And** the `detail` contains no validation message

#### Scenario: The Screen is invalid

- **Given** a published Screen `pix_home` that does not validate against
  `Screen`
- **When** the client sends `GET /mobile/v1/screens/pix_home` with the baseline
  request
- **Then** the response status is `500`
- **And** the `code` is `SDUI_INVALID_SCREEN`

#### Scenario: A Screen references a missing Feature

- **Given** a published Screen `pix_home` with a `feature` Component whose
  `featureId` is `pix_missing`
- **And** a Mobile Configuration without the Feature `pix_missing`
- **When** the client sends `GET /mobile/v1/screens/pix_home` with the baseline
  request
- **Then** the response status is `500`
- **And** the `code` is `SDUI_INVALID_SCREEN`

#### Scenario: The compatibility policy is invalid

- **Given** a compatibility policy that cannot be parsed
- **When** the client sends `GET /mobile/v1/configuration` with the baseline
  request
- **Then** the response status is `500`
- **And** the `code` is `SDUI_INTERNAL_ERROR`
- **And** the `detail` names no file and no policy value

### Requirement: Contract Version check

On the Screen operation, when `X-SDUI-Contract-Version` is lower than the
Contract Version of the Screen, the service SHALL answer `406` with the `code`
`SDUI_UNSUPPORTED_CONTRACT` and the detail
`The client cannot safely interpret this screen contract.` A client value that
is equal to or higher than the Contract Version of the Screen passes the check.

The configuration operation SHALL NOT answer `406`.

#### Scenario: A client contract below the Screen contract

- **Given** the Screen `pix_home` with Contract Version `2`
- **And** the baseline request with `X-SDUI-Contract-Version: 1`
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `406`
- **And** the `code` is `SDUI_UNSUPPORTED_CONTRACT`

#### Scenario: A client contract above the Screen contract

- **Given** the Screen `pix_home` with Contract Version `1`
- **And** the baseline request with `X-SDUI-Contract-Version: 3`
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `200`

#### Scenario: The contract check runs before the Component check

- **Given** the Screen `pix_home` with Contract Version `2` and a `text`
  Component
- **And** the baseline request with `X-SDUI-Contract-Version: 1` and
  `X-SDUI-Component-Versions: spacer=1,feature=1`
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `406`
- **And** the `code` is `SDUI_UNSUPPORTED_CONTRACT`

### Requirement: Capability filtering

The service SHALL treat a missing `X-App-Capabilities` header as an empty
declared Capability set. A Capability never authorizes anything.

- A Feature without `requiredCapabilities` SHALL always pass the filter.
- A Feature with `requiredCapabilities` SHALL pass the filter only when every
  name in `requiredCapabilities` is in the declared Capability set.
- The configuration operation SHALL leave out of `features` each Feature that
  does not pass the filter.
- The Screen operation SHALL leave out each `feature` Component whose
  `featureId` names a Feature that does not pass the filter.
- The service SHALL keep the order of the remaining Features and Components.
- The filter SHALL NOT change a Feature that passes it. `visible` and
  `enabled` stay as published.

#### Scenario: A Feature is left out when its Capability is missing

- **Given** a Mobile Configuration with the Feature `pix_qr` (no required
  Capability) and the Feature `pix_nfc` (requires `PIX_NFC`)
- **And** the baseline request with `X-App-Capabilities: PIX_QR`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `200`
- **And** `features` contains `pix_qr`
- **And** `features` does not contain `pix_nfc`

#### Scenario: A Feature is kept when every Capability is declared

- **Given** the same Mobile Configuration
- **And** the baseline request with `X-App-Capabilities: PIX_QR,PIX_NFC`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** `features` contains `pix_qr` and `pix_nfc`, in that order

#### Scenario: A missing Capability header is an empty set

- **Given** the same Mobile Configuration
- **And** the baseline request without `X-App-Capabilities`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** `features` contains `pix_qr`
- **And** `features` does not contain `pix_nfc`

#### Scenario: A Feature Component is left out with its Feature

- **Given** the Screen `pix_home` with a `text` Component, a `feature`
  Component for `pix_qr`, and a `feature` Component for `pix_nfc`
- **And** the Feature `pix_nfc` requires `PIX_NFC`
- **And** the baseline request without `X-App-Capabilities`
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `200`
- **And** `components` contains the `text` Component and the `feature`
  Component for `pix_qr`, in the published order
- **And** `components` contains no Component with `featureId` `pix_nfc`

#### Scenario: A Component that is left out is not checked

- **Given** the Screen `pix_home` whose only `feature` Component is for
  `pix_nfc`
- **And** the Feature `pix_nfc` requires `PIX_NFC`
- **And** the baseline request without `X-App-Capabilities` and with
  `X-SDUI-Component-Versions: text=1,spacer=1`
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `200`

### Requirement: Component compatibility check

On the Screen operation, after Capability filtering, the service SHALL check
each remaining Component. A Component is supported when
`X-SDUI-Component-Versions` declares a version for its `type`, and that
version, written in decimal, is one entry of its `compatibilityVersion`. When at
least one Component is not supported, the service SHALL answer `406` with the
`code` `SDUI_UNSUPPORTED_COMPONENT`. The detail SHALL be
`The client cannot render the required component types: <types>.`, where
`<types>` lists each unsupported `type` once, in alphabetical order, separated
by `, `.

#### Scenario: A Component type that the client does not declare

- **Given** the Screen `pix_home` with a `text` Component
- **And** the baseline request with
  `X-SDUI-Component-Versions: spacer=1,feature=1`
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `406`
- **And** the `code` is `SDUI_UNSUPPORTED_COMPONENT`
- **And** the `detail` contains `text`

#### Scenario: A Component version that is not compatible

- **Given** the Screen `pix_home` with a `text` Component whose
  `compatibilityVersion` is `["1"]`
- **And** the baseline request with
  `X-SDUI-Component-Versions: text=2,spacer=1,feature=1`
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `406`
- **And** the `code` is `SDUI_UNSUPPORTED_COMPONENT`

### Requirement: Component self-description

Every Component in a Screen SHALL carry a non-empty `compatibilityVersion`
list. The Renderer SHALL still check each `(type, version)` pair, and SHALL
apply a fallback or reject the Screen when it cannot render a Component
safely. The Renderer SHALL handle an unknown Component `type`.

#### Scenario: Every served Component describes its compatibility

- **Given** the baseline request
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** each Component in `components` has a non-empty
  `compatibilityVersion`

### Requirement: Language negotiation

The service SHALL negotiate `Accept-Language` against the supported locales:

- A language range matches a supported locale when the two are equal without
  regard to case, when the range is a prefix of the locale followed by `-`
  (for example `pt` matches `pt-BR`), or when the range is `*`.
- A range with `q=0` matches nothing.
- The service SHALL select the matching locale of the range with the highest
  `q` value. When two ranges have the same `q` value, the first range wins.
- When no range matches, the service SHALL select `pt-BR`.

A language mismatch SHALL NOT fail a request. The service SHALL send the
selected locale in `Content-Language` on each `200` and `304` answer.

#### Scenario: An exact locale

- **Given** the baseline request with `Accept-Language: pt-BR`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `200`
- **And** `Content-Language` is `pt-BR`

#### Scenario: An unsupported language falls back to pt-BR

- **Given** the baseline request with `Accept-Language: en-US`
- **When** the client sends `GET /mobile/v1/screens/pix_home`
- **Then** the response status is `200`
- **And** `Content-Language` is `pt-BR`

#### Scenario: A language prefix matches the locale

- **Given** the baseline request with `Accept-Language: fr;q=0.9, pt;q=0.8`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** `Content-Language` is `pt-BR`

### Requirement: Representation headers

Each `200` answer of a mobile operation SHALL carry:

- `X-Correlation-ID`: the effective Correlation ID;
- `X-Contract-Version`: the Contract Version of the document;
- `X-Configuration-Revision` (configuration operation) or `X-Screen-Revision`
  (Screen operation): the `revision` of the document, or `1` when the document
  has no `revision`;
- `Content-Language`: the selected locale;
- `ETag`: the entity tag of the representation;
- `Last-Modified`: see "Last-Modified";
- `Cache-Control`: `private, max-age=300`;
- `Vary`: `X-App-Platform, X-App-Build, X-Country-Code, Accept-Language, X-App-Capabilities`.

#### Scenario: A configuration answer carries the representation headers

- **Given** the baseline request
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `200`
- **And** the response has the headers `X-Correlation-ID`,
  `X-Contract-Version`, `X-Configuration-Revision`, `Content-Language`,
  `ETag`, `Last-Modified`, `Cache-Control`, and `Vary`
- **And** `Cache-Control` is `private, max-age=300`

### Requirement: Entity tag

The service SHALL compute the `ETag` after Capability filtering and language
negotiation, from the representation that it sends. The `ETag` SHALL be a
strong entity tag. It SHALL be derived from a digest of a canonical
serialization of the body and from the selected locale, not from file metadata
or the current time. Two representations that differ in body or in
`Content-Language` SHALL have different entity tags. The same representation
SHALL always have the same entity tag.

#### Scenario: The entity tag varies with the Capability set

- **Given** a Mobile Configuration with the Feature `pix_qr` and the Feature
  `pix_nfc` (requires `PIX_NFC`)
- **When** one client sends `GET /mobile/v1/configuration` with
  `X-App-Capabilities: PIX_QR`
- **And** another client sends it with `X-App-Capabilities: PIX_QR,PIX_NFC`
- **Then** the two `ETag` values are different

#### Scenario: The entity tag is stable for the same representation

- **Given** an unchanged Mobile Configuration
- **When** the client sends `GET /mobile/v1/configuration` twice with the
  baseline request
- **Then** the two `ETag` values are equal

#### Scenario: Capability sets that give the same body share the entity tag

- **Given** a Mobile Configuration in which no Feature requires `PAYMENT`
- **When** one client sends `GET /mobile/v1/configuration` with
  `X-App-Capabilities: PIX_QR`
- **And** another client sends it with `X-App-Capabilities: PIX_QR,PAYMENT`
- **Then** the two bodies are equal
- **And** the two `ETag` values are equal

### Requirement: Last-Modified

The service SHALL send `Last-Modified` on each `200` and `304` answer of a
mobile operation, as an HTTP date in IMF-fixdate format:

- the configuration operation: the publication time of the Mobile
  Configuration;
- the Screen operation: the later of the publication time of the Screen and
  the publication time of the Mobile Configuration, because Capability
  filtering of the Screen depends on the Mobile Configuration.

The publication time SHALL be truncated to whole seconds.

#### Scenario: Last-Modified comes from the publication time

- **Given** a Mobile Configuration published at `2026-07-29T12:00:00Z`
- **When** the client sends `GET /mobile/v1/configuration` with the baseline
  request
- **Then** `Last-Modified` is `Wed, 29 Jul 2026 12:00:00 GMT`

#### Scenario: A Screen uses the later publication time

- **Given** a Screen `pix_home` published at `2026-07-29T12:00:00Z`
- **And** a Mobile Configuration published at `2026-08-01T09:30:00Z`
- **When** the client sends `GET /mobile/v1/screens/pix_home` with the
  baseline request
- **Then** `Last-Modified` is `Sat, 01 Aug 2026 09:30:00 GMT`

### Requirement: Conditional request by entity tag

When the request has `If-None-Match`, the service SHALL use it and SHALL ignore
`If-Modified-Since`. The service SHALL answer `304` without a body when
`If-None-Match` is `*`, or when one entry of its comma-separated list is equal
to the current `ETag` by weak comparison (a `W/` prefix is ignored). Otherwise
the service SHALL answer `200`.

A `304` answer SHALL carry `X-Correlation-ID`, `ETag`, `Last-Modified`,
`Content-Language`, `Cache-Control`, and `Vary`, with the values that a `200`
answer would carry.

#### Scenario: A matching entity tag gives 304

- **Given** a client that has the current `ETag` of the Mobile Configuration
  for the baseline request
- **When** the client sends `GET /mobile/v1/configuration` with that tag in
  `If-None-Match`
- **Then** the response status is `304`
- **And** the response has no body
- **And** the response has the same `ETag`
- **And** the response has `Last-Modified`

#### Scenario: A matching entity tag in a list gives 304

- **Given** a client that has the current `ETag` of the Screen `pix_home`
- **When** the client sends `GET /mobile/v1/screens/pix_home` with
  `If-None-Match: "old-tag", <current tag>`
- **Then** the response status is `304`

#### Scenario: A different entity tag gives 200

- **Given** the baseline request with `If-None-Match: "old-tag"`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `200`

#### Scenario: The entity tag wins over the date

- **Given** a Mobile Configuration published at `2026-07-29T12:00:00Z`
- **And** the baseline request with `If-None-Match: "old-tag"` and
  `If-Modified-Since: Thu, 30 Jul 2026 12:00:00 GMT`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `200`

#### Scenario: A filtered representation is a different entity

- **Given** a client that has the `ETag` of the Mobile Configuration for
  `X-App-Capabilities: PIX_QR,PIX_NFC`
- **And** the Feature `pix_nfc` requires `PIX_NFC`
- **When** the client sends `GET /mobile/v1/configuration` with that tag in
  `If-None-Match` and with `X-App-Capabilities: PIX_QR`
- **Then** the response status is `200`

### Requirement: Conditional request by date

When the request has no `If-None-Match` and has an `If-Modified-Since` value
that is a valid HTTP date, the service SHALL answer `304` without a body when
the `Last-Modified` time is equal to or earlier than that date. Otherwise the
service SHALL answer `200`. When the `If-Modified-Since` value is not a valid
HTTP date, the service SHALL ignore it and SHALL NOT answer `400`.

#### Scenario: An unchanged document gives 304 by date

- **Given** a Mobile Configuration published at `2026-07-29T12:00:00Z`
- **And** the baseline request with
  `If-Modified-Since: Wed, 29 Jul 2026 12:00:00 GMT` and without
  `If-None-Match`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `304`
- **And** `Last-Modified` is `Wed, 29 Jul 2026 12:00:00 GMT`

#### Scenario: A newer document gives 200 by date

- **Given** a Mobile Configuration published at `2026-07-29T12:00:00Z`
- **And** the baseline request with
  `If-Modified-Since: Tue, 28 Jul 2026 12:00:00 GMT` and without
  `If-None-Match`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `200`

#### Scenario: A malformed date is ignored

- **Given** the baseline request with `If-Modified-Since: yesterday` and
  without `If-None-Match`
- **When** the client sends `GET /mobile/v1/configuration`
- **Then** the response status is `200`

### Requirement: Probes

The service SHALL declare and serve `GET /health` and `GET /ready` as the
platform spec `docs/specs/operational-surface.md` defines. A probe SHALL NOT
require a mobile header. The service SHALL be ready only when the Mobile
Configuration, the Screen collection, the compatibility policy, and the
publication time load and validate, and every Screen `featureId` resolves.
When the service is not ready, `GET /ready` SHALL answer `503` with the `code`
`SDUI_NOT_READY`.

#### Scenario: A probe needs no mobile header

- **Given** a running service
- **When** a client sends `GET /health` without any mobile header
- **Then** the response status is `200`
- **And** the body is `{"status":"ok"}`

#### Scenario: The service is not ready with an invalid Screen collection

- **Given** a Screen collection that does not validate against `Screen`
- **When** a client sends `GET /ready`
- **Then** the response status is `503`
- **And** the `code` is `SDUI_NOT_READY`
- **And** the body names no file and no validation message

#### Scenario: The service is ready when every document validates

- **Given** valid published documents and valid server-side data
- **When** a client sends `GET /ready`
- **Then** the response status is `200`
- **And** the body is `{"status":"ready"}`

### Requirement: Contract parity

The service SHALL publish its OpenAPI description at `GET /openapi.json`. The
published description SHALL be equal, as data, to
`sdui-service/contracts/openapi.yaml`. The service SHALL NOT generate the
description from code, and SHALL NOT add, remove, or change any member.

#### Scenario: The published description is the contract

- **Given** a running service
- **When** a client sends `GET /openapi.json`
- **Then** the response status is `200`
- **And** the parsed body is equal to the parsed
  `sdui-service/contracts/openapi.yaml`

## Limits

- `X-App-Capabilities` and `X-SDUI-Component-Versions` each have at most 32
  entries and at most 512 characters.
- When the Component catalog grows beyond these limits, a new decision must
  replace the enumeration with an aggregate Renderer version or a versioned
  manifest ([[adr-sdui-001]]).
