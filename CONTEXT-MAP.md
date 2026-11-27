# Context Map

OpenPix JSR backend: a Pix payment study system split into bounded contexts that integrate only through their published OpenAPI contracts.

## Contexts

- [SDUI](./sdui-service/CONTEXT.md) — evaluated mobile configuration and server-driven screen composition
- [Decoding](./decoding-service/CONTEXT.md) — strict interpretation of raw Pix payloads into decoded instructions
- [Payment](./payment-service/CONTEXT.md) — payment lifecycle, idempotent creation, and asynchronous execution
- Observability — documented boundary only; observes the other contexts without owning business rules (no service, no glossary yet)
- Platform — cross-cutting contract governance (`docs/`); owns no domain language of its own

## Relationships

- **Decoding → Payment**: Decoding produces a Decoded Instruction; the client copies its normalized fields into a payment creation request. Payment never receives a raw Pix Payload and never calls Decoding at runtime.
- **SDUI ↔ Payment**: No runtime relationship. SDUI may present a payment entry point as a Feature; it never carries payment state.
- **Observability → SDUI, Decoding, Payment**: Collects health, metrics, logs, and traces; never receives Pix keys, payloads, account data, or idempotency keys.
- **Platform → all**: Governs contract ownership, error envelope, correlation, and versioning conventions.

## Shared language

**Contract**:
The OpenAPI document a service owns at `<service>/contracts/openapi.yaml`; the only interface between contexts.
_Avoid_: API spec, schema file

**Problem Details**:
The error response envelope every context returns, carrying a stable machine `code` and the effective correlation identifier.
_Avoid_: error object, error payload

**Correlation ID**:
The end-to-end identifier that a client supplies or a service generates, echoed on every response.
_Avoid_: request ID (a distinct, per-hop identifier)
