# payment-service

Payment lifecycle boundary. It creates a Payment from normalized
decoded-instruction data, confirms or fails it through an Executor port, and
serves Owner-scoped retrieval and Payment History. Creation is idempotent per
Owner and Idempotency Key. Responses under `/payments` are never cacheable.

## Sources of truth

- `CONTEXT.md` — the glossary of this context. Use its terms (User, Owner,
  Payee, Claim, Claim Lease, Terminal State). Do not use the terms that the
  glossary lists under _Avoid_.
- `docs/` — the Akashic OKF v0.2 vault of this context:
  - `docs/specs/payment-lifecycle.md` (`rfc-payment-001`) — the behavioral
    spec. Its Given/When/Then scenarios are the acceptance suite.
  - `docs/adr/0001-aggregate-state-machine.md` (`adr-payment-001`) — the
    aggregate state machine and the two idempotency boundaries.
  - `docs/adr/0002-expired-claim-fails-intent.md` (`adr-payment-002`) — an
    expired Claim fails the Payment; at-most-once execution.
- `contracts/openapi.yaml` — the authoritative OpenAPI 3.2.0 contract
  (version `1.1.0`). It is the only interface of this service. Payment History
  is declared under `query:` on `/payments/history`.
- Platform rules (read, do not edit from this service): `../CONTEXT-MAP.md`,
  `../docs/AGENTS.md` (vault rules), `../docs/adr/0002-unified-problem-details.md`,
  `../docs/adr/0003-shared-operational-surface.md`, and
  `../docs/specs/operational-surface.md`.

## Rules

- **Vault:** every `.md` file under `docs/` is an OKF node. ADRs are
  `docs/adr/NNNN-<slug>.md`, specs are `docs/specs/<topic>.md`. A frontmatter
  relation targets only a node in this vault. Refer to platform nodes in prose.
- **Contract-first:** change the spec and the contract together. Keep every
  status mapping and `PAYMENT_*` code unless a decision changes it.
- **No raw payloads:** `POST /payments` accepts normalized fields only. There
  is no BR Code field and no runtime call to the Decoding context.
- **Financial data hygiene:** Pix keys, account data, Idempotency Key values,
  API keys, raw payloads, and internal database ids never appear in logs,
  metrics, or traces.
- **Auth:** the `X-API-Key` header identifies the User. `/health` and `/ready`
  need no auth.
- **No DICT surface:** no key registration, portability, claim, or key-registry
  operation exists.

## Stage 1 gate

Run from the repository root. `akashic lint` v0.1.0 exits 0 even when the
vault is invalid, so also check the verdict line:

```bash
akashic lint --vault payment-service/docs --strict | tee /dev/stderr | grep -q 'valid = true' \
  && uv run scripts/check_contracts.py payment-service
```

## Frozen legacy implementation

The Python sources and tests in this directory are frozen legacy, kept at the
tag `python-reference-v1` as porting material. Do not change them. Their
contract-parity tests (the served OpenAPI document equals
`contracts/openapi.yaml`) may fail against the corrected contract. Do not fix
these tests. The Rust port replaces this code and must pass the spec scenarios.
