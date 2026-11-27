---
id: spec-pre-port-spec-correction
title: "Pre-Port Spec Correction and Akashic Vault Migration"
type: Architecture
status: active
valid_from: 2026-11-27
artifact: spec
scope:
  system: pix-jsr-backend
  env: dev
relations: []
tags:
  - spec
  - vault-migration
  - pre-port
---
# Pre-Port Spec Correction and Akashic Vault Migration

## Problem Statement

The maintainers want to rewrite the OpenPix JSR backend in Rust and keep every behavioral requirement. The requirements that a Rust port must satisfy are split across two layers that drift: OpenSpec (`openspec/`) holds behavioral specs, and `docs/` holds architecture notes. Both layers embed Python, FastAPI, and Pydantic details that do not apply to a rewrite.

The current sources of truth also disagree with each other:

- The SDUI contract promises `426`, Capability filtering, `Accept-Language` negotiation, and `If-Modified-Since`, but the runtime does none of these. One Screen references a Feature that the Mobile Configuration does not contain.
- The three contracts use three different Problem Details shapes.
- The SDUI and Decoding contexts have no health, readiness, or metrics surface.
- The Payment history declares `post` to work around an OpenAPI limit that OpenAPI 3.2.0 removed.
- A crash between Claim and finalization leaves a Payment in `created` forever.
- Several notes link to documents that do not exist. The generated knowledge graph is stale and cannot be rebuilt.
- The SDUI context has no behavioral spec.
- The notes mix Portuguese and English.

A Rust port that starts from these sources would copy their contradictions and their Python assumptions.

## Solution

Before any Rust code is written, the maintainers get one corrected, language-agnostic, machine-checkable source of truth:

- One Akashic OKF v0.2 vault per bounded context: a platform vault at `docs/` and one vault per service at `<service>/docs/`. Each vault passes `akashic lint --strict`.
- A root context map and one glossary per service.
- One behavioral spec per capability, beside the ADRs that explain it.
- Contracts upgraded to OpenAPI 3.2.0 that agree with the specs.
- Fixtures that satisfy the contracts.
- OpenSpec retired. Its durable content is promoted into the vaults, and its process artifacts are dropped.
- The Python implementation frozen at the `python-reference-v1` tag as porting material, then deleted after the Rust port passes the corrected specs.

## User Stories

### Vault and navigation

1. As a maintainer, I want one Akashic vault per bounded context, so that each service owns its decisions next to its code and its contract.
2. As a maintainer, I want a platform vault that holds only cross-service decisions, so that local decisions do not appear to be platform-wide.
3. As a maintainer, I want every vault to pass `akashic lint --strict`, so that broken links, cycles, and malformed frontmatter fail fast.
4. As a maintainer, I want relation types mapped to the OKF vocabulary, so that the lint accepts the existing graph edges without loss of meaning.
5. As a maintainer, I want inverse relations (for example `observed_by`) removed, so that each edge is stated once in its forward direction.
6. As a maintainer, I want `accepted` decisions mapped to `active`, so that their lifecycle status stays correct under OKF.
7. As a maintainer, I want ADRs named `NNNN-<slug>.md` and numbered per vault, so that new decisions use the same scaffold as migrated ones.
8. As a maintainer, I want each RFC split into its spec (behavior) and its paired ADR (rationale and rejected alternatives), so that nothing lives in two places.
9. As a maintainer, I want the old graph schema and ontology reduced to one vocabulary concept node, so that the reader can see how the old relation names map to OKF.
10. As a maintainer, I want the stale generated JSON-LD graph deleted, so that nobody trusts a projection that cannot be rebuilt.
11. As a maintainer, I want the verbatim BACEN canon moved out of the linted vault and indexed by a guide node, so that external documents stay unedited and the vault still links to them.
12. As a maintainer, I want all vault content in English, so that one reader can follow every context.
13. As a contributor, I want a root context map and one glossary per service, so that I use the same term for the same concept.
14. As a contributor, I want the glossary to use Payee, User, and Owner, and to avoid "recipient", "caller", and "payer", so that the Decoding and Payment contexts name the same parties the same way.
15. As a contributor, I want the documentation agent guidance to describe the vault workflow and the lint gate, so that I do not follow retired OpenSpec rules.

### OpenSpec retirement

16. As a maintainer, I want the canonical OpenSpec specs promoted into the vault of the service that owns them, so that behavioral requirements stay next to the contract they constrain.
17. As a maintainer, I want the archived design, review, and retrospective records kept as sanitized evidence nodes, so that the council review lessons survive without Python test-runner noise.
18. As a maintainer, I want proposals, plans, task lists, verification records, and the OpenSpec config dropped, so that process artifacts of a retired workflow do not look like requirements.
19. As a maintainer, I want the `openspec/` directory deleted after promotion, so that only one spec layer exists.
20. As a maintainer, I want a platform ADR that records the retirement of OpenSpec and the vault topology, so that a future reader knows why the two layers were merged.

### Sanitization

21. As a Rust implementer, I want ADRs and specs that describe patterns instead of framework mechanisms (for example "typed request context extraction" instead of "FastAPI dependencies"), so that I can apply them in any language.
22. As a Rust implementer, I want the existing decision identifiers kept through sanitization, so that history and links stay traceable.
23. As a Rust implementer, I want "Purpose: TBD" replaced with a real purpose in every spec, so that each capability states why it exists.
24. As a reader, I want the stale "only implemented service" statements removed, so that the guidance matches the repository.

### Platform

25. As a client developer, I want one Problem Details shape (`type`, `title`, `status`, `detail`, `code`, `correlationId`, optional `instance`, optional `errors`) in every contract, so that one error parser works for all services.
26. As a client developer, I want each service to keep its existing `400`/`422` mapping and `code` values, so that the unification does not change tested behavior.
27. As a client developer, I want each service to constrain `code` to its own values, so that machine codes stay stable and service-owned.
28. As an operator, I want `GET /health` and `GET /ready` declared in every contract, without auth and without internals, so that every service can be probed the same way.
29. As an operator, I want metrics on a separate port that the deployment configures, so that metrics stay off the public interface.
30. As an operator, I want readiness to mean "resources load and validate" for SDUI, "startup complete" for Decoding, and "database answers and consumer runs" for Payment, so that traffic arrives only when a service can serve it.
31. As an operator, I want correlation, W3C trace context, and redaction of sensitive data required in every context, so that the observability contract is uniform before a shared crate exists.
32. As a maintainer, I want the dangling observability RFC and ADR links replaced by a real platform operational-surface spec and ADR, so that the graph has no broken references.
33. As a maintainer, I want all three contracts on OpenAPI 3.2.0, so that one parser and one parity test serve every service.

### SDUI

34. As a mobile Renderer, I want a behavioral SDUI spec, so that the server's prevention layer has testable rules like the other contexts.
35. As a mobile Renderer, I want a `426` Problem Details response with `minimumSupportedBuild` when my build is below the supported minimum, so that I can send the user to the store.
36. As a maintainer, I want the minimum supported build, version, and store URL kept in a server-only policy that is never returned as a document, so that rollout policy stays internal.
37. As a mobile Renderer, I want the `426` check after header validation (`400`) and before contract and component checks (`406`), so that the order of failures is deterministic.
38. As a mobile Renderer, I want the existing configuration compatibility block to stay a soft "update recommended" signal, so that a soft recommendation and a hard block stay separate.
39. As a mobile Renderer, I want Features left out when I did not declare every Capability they require, so that I never receive an entry point I cannot use.
40. As a mobile Renderer, I want a `feature` Component left out of a Screen when its Feature is left out, so that a Screen never references missing catalog entries.
41. As a mobile Renderer, I want a missing `X-App-Capabilities` header treated as an empty set, so that the default is the safest representation.
42. As a mobile Renderer, I want the ETag computed after filtering, so that two filtered representations never share a validator.
43. As a mobile Renderer, I want `Accept-Language` negotiated against the supported locales, with fallback to `pt-BR` and the selected locale in `Content-Language`, so that a language mismatch never fails a Screen.
44. As a mobile Renderer, I want `Last-Modified` on `200` and `304` from each document's publication time, so that I can revalidate without an entity tag.
45. As a mobile Renderer, I want `If-Modified-Since` honored only when `If-None-Match` is absent, and a malformed date ignored, so that the service follows RFC 9110 precedence.
46. As a maintainer, I want every `featureId` on every Screen to resolve to a Feature in the Mobile Configuration, so that the pre-publication reference check holds. The `tap2transfer` Feature is added as visible and disabled, and it requires `TAP2TRANSFER`.
47. As a maintainer, I want the `pix_nfc` Feature to require `PIX_NFC`, so that NFC entry points reach only clients that declare NFC.
48. As a client developer, I want the SDUI service to serve its contract verbatim, so that it matches the Decoding and Payment parity rule.
49. As a maintainer, I want the medium brief kept as a guide node with a caveat that the maintainers write publications separately, so that the brief is not read as the publication source.

### Decoding

50. As a Rust implementer, I want the spec to state that the 512-character envelope check runs before the printable-ASCII check, so that the error precedence stays identical.
51. As a Rust implementer, I want the spec to state that Decoding accepts any valid EMV amount (from `0.00`, up to 10 integer digits), so that transaction bounds stay a Payment rule.
52. As a Rust implementer, I want the CRC16-CCITT-FALSE parameters and the known-answer vectors recorded in the spec, so that the port does not depend on a standard-library CRC routine.
53. As a client developer, I want "Payee" used where the docs said "recipient", so that the Decoding and Payment contexts use the same name.

### Payment

54. As a client developer, I want Payment History declared as a native `query` operation, so that the contract states the method the runtime actually serves.
55. As a client developer, I want `POST` on the history path to return `405`, because the contract does not declare it, so that no client relies on the old workaround.
56. As a client developer, I want the Payment contract version raised to `1.1.0`, so that the method declaration change is visible without a breaking major version.
57. As a User, I want a Payment whose Claim Lease expires before finalization to become `failed`, so that a crash never leaves my Payment in `created` forever.
58. As a User, I want an expired Claim to fail instead of re-queueing, so that a non-idempotent Executor can never move my money twice.
59. As an operator, I want an Executor call timeout (default 30 s) that is shorter than the Claim Lease (default 300 s, configurable), so that a slow call fails before its lease expires.
60. As an operator, I want expired Claims swept on each consumer tick with the internal reason `EXECUTION_LEASE_EXPIRED`, so that recovery needs no separate process.
61. As an operator, I want an Executor result that arrives after lease expiry to be discarded and logged without sensitive fields, so that a Terminal State never changes.
62. As a Rust implementer, I want the persistence spec to require SQLite WAL mode, a busy timeout, and fixed-width UTC RFC 3339 timestamps, so that keyset ordering by text stays chronological.
63. As a maintainer, I want a Payment ADR that records "expired Claim fails the Payment" with its rejected alternative (re-queue), so that nobody "fixes" it into at-least-once delivery.
64. As a contributor, I want "User" and "Owner" used where the docs said "caller" or "payer", so that ownership scoping has one name.

### Python freeze

65. As a Rust implementer, I want the Python implementation frozen at the `python-reference-v1` tag, so that its test cases and CRC vectors stay available as porting material.
66. As a maintainer, I want the agent guidance to say that the Python code is frozen legacy and that its contract-parity tests may fail against the corrected contracts, so that nobody updates code that will be deleted.

## Implementation Decisions

- **Vault topology.** There is one OKF v0.2 vault per bounded context: the platform vault at `docs/` (set in the Akashic configuration) and one vault per service at `<service>/docs/`. Each vault has `adr/` and `specs/`. The platform vault also has `contexts/`, `concepts/`, `guides/`, and `archive/`. The old `architecture/` nesting is flattened.
- **Cross-vault links.** Frontmatter relations resolve only inside one vault, as `L004` requires. A link across vaults is a prose wikilink or a context-map entry, never a frontmatter relation. Edges between contexts live on the platform context nodes, where all context IDs resolve.
- **Glossaries.** The root context map and one glossary per service sit outside the vaults, so the lint does not scan them. They hold only terms, never implementation.
- **Relation mapping.** `belongs_to`, `governs`, `governed_by`, and `decided_by` become `depends_on`. `produces_for`, `observes`, `related_to`, and `contains` become `relates_to`. `resolves` stays as is. `observed_by` and `defines` are dropped where a forward edge already states them, as `L011` requires.
- **Status mapping.** `accepted` becomes `active`. Superseded decisions stay `superseded`, and their successor carries a `supersedes` edge.
- **Renumbering and RFC split.**
  - Platform: ADR 0001 (service-local contracts), 0002 (unified Problem Details), 0003 (shared operational surface), 0004 (retire OpenSpec into the vault). Specs: contract-first boundaries (from the platform RFC) and the operational surface (new).
  - SDUI: ADR 0001 (typed request context extraction), 0002 (static JSON runtime source). Spec: the SDUI mobile contract (from the SDUI RFC plus the new rules).
  - Decoding: ADR 0001 (stateless payload decoding). Spec: Pix payload decoding (from the RFC plus the OpenSpec spec).
  - Payment: ADR 0001 (aggregate state machine), 0002 (expired Claim fails the intent). Spec: Payment lifecycle (from the RFC plus the OpenSpec spec).
- **Archive.** The design, review, and retrospective records of the two archived changes become `Evidence` nodes under the platform archive. The proposals, plans, task lists, verification records, and OpenSpec config are dropped.
- **BACEN canon.** It moves to a repository-root `reference/` directory without edits. A platform guide node indexes it and keeps the existing `ref-bacen-pix-dict` identifier.
- **Problem Details contract.** All three contracts share the same schema shape. Each service constrains `code` with its own pattern or enum. Status mappings and code values do not change.
- **Operational contract.** Each contract declares `GET /health` and `GET /ready` with `security: []`. Metrics are not in the contracts. The metrics port comes from deployment configuration.
- **OpenAPI 3.2.0.** All three contracts move to `openapi: 3.2.0`. The Payment contract declares `query:` for the history path, removes `x-runtime-method`, and moves to version `1.1.0`.
- **SDUI schema changes.** `Feature` gains an optional `requiredCapabilities` array of Capability names. The minimum-build policy and the per-document `publishedAt` are server-side data, not part of any response body.
- **SDUI fixtures.** `tap2transfer` is added to the Mobile Configuration (visible, disabled, requires `TAP2TRANSFER`). `pix_nfc` requires `PIX_NFC`. A compatibility policy resource is added for the `android` platform.
- **Claim Lease.** Default Executor timeout 30 s. Default Claim Lease 300 s, configurable, and always longer than the timeout. Each consumer tick sweeps expired Claims to `failed` with `EXECUTION_LEASE_EXPIRED`. A late Executor result is discarded.
- **Language.** All vault content is English. The BACEN canon keeps its original languages.
- **Python freeze.** The `python-reference-v1` tag marks commit `79c6df4`. Python sources and tests stay unchanged until the Rust port replaces them.
- **Delivery.** All work happens on the `docs/akashic-vault-migration` branch, one commit per slice, through the `pr` skill and the `integrator` agent. Nothing is pushed without approval.

## Testing Decisions

A good check here verifies observable artifacts (lint verdicts, parsed contracts, fixture validity, and diffs), not how they were produced. Three seams cover the change:

1. **Vault seam (primary).** `akashic lint --strict` passes on each of the four vaults. This covers frontmatter shape, IDs, relation targets, cycles, supersession, and validity dates. It is the gate before every commit.
2. **Contract and fixture seam.** Each contract parses as OpenAPI 3.2.0. Every inline example validates against the schema it illustrates. The SDUI fixtures validate against `AppConfiguration` and `Screen`, and every Screen `featureId` resolves to a Feature in the Mobile Configuration. Prior art: the Python suites' "served OpenAPI equals contract" assertions and example validation, at the `python-reference-v1` tag.
3. **Freeze seam.** No Python source or test file differs from the `python-reference-v1` tag.

The spec scenarios (Given/When/Then) in each service spec are the acceptance suite for the Rust port. This change writes them, and the Rust port runs them later.

## Out of Scope

- Any Rust code, Cargo workspace, or shared platform crate.
- Changes to the Python implementation, including making its tests pass against the corrected contracts.
- A standalone observability service.
- A knowledge-graph generator or any JSON-LD projection.
- Changing any status mapping or `code` value of an existing endpoint.
- A real Executor, DICT operations, mTLS, or Open Finance integration.
- Edits to the content of the BACEN canon.
- Pushing the branch, pushing the tag, or opening a pull request.

## Further Notes

- After Slice 4, the frozen Python contract-parity tests are expected to fail. The agent guidance records this.
- When the platform ADR 0004 (retire OpenSpec) exists, this spec gains a `depends_on` edge to it. The edge is left out now because `L004` rejects a target that does not exist yet.
- Inference, not verified: Rust OpenAPI crates may not support 3.2.0 yet. The contract seam can parse YAML generically and validate examples with a JSON Schema validator, so this is not a blocker.
- The `python-reference-v1` tag exists only in the local repository until you approve a push.
