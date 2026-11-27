# decoding-service

Stateless Pix/BR Code decoding boundary. It accepts a raw Pix Payload and
returns a Decoded Instruction, or a Problem Details document when the payload
fails strict validation. It owns the **decoding** bounded context.

## Sources of truth

Read these before you change the Decoding context:

- `CONTEXT.md` — the Decoding glossary. Use its terms (Payee, Pix Key, Decoded
  Instruction, Location, Merchant). Do not use "recipient", "payer", or
  "caller".
- `docs/` — the Decoding vault (Akashic OKF v0.2):
  - `docs/adr/0001-stateless-payload-decoding.md` — the boundary decision
    (`adr-decoding-001`).
  - `docs/specs/pix-payload-decoding.md` — the behavioral spec
    (`rfc-decoding-001`): the ten-step validation order, the TLV, charset, and
    CRC16 rules, the CRC known-answer vectors, the error mapping, and the
    Given/When/Then acceptance scenarios.
- `contracts/openapi.yaml` — the OpenAPI 3.2.0 contract. It is the only
  interface of this service.
- Platform rules that also apply: `../CONTEXT-MAP.md`, `../docs/AGENTS.md`,
  platform ADR 0002 (`../docs/adr/0002-unified-problem-details.md`), platform
  ADR 0003 (`../docs/adr/0003-shared-operational-surface.md`), and
  `../docs/specs/operational-surface.md`.

## Rules

- **Boundary:** decoding validates and normalizes only. It never creates or
  persists a payment, and never references the internal model of another
  service.
- **Never log** the Pix Payload or the Pix Key.
- **Contract-first:** change the contract and the spec first, then the
  implementation. Error `code` values come only from the `DecodeErrorCode`
  enum of the contract.
- **Stateless:** no caching, no ETags, no persistence.
- **Vault:** every Markdown file under `docs/` is an OKF node. A frontmatter
  relation must target a node inside this vault. Refer to platform nodes in
  prose only.

## Frozen legacy implementation

The Python code in this directory (`*.py`, `_tests/`, `pytest.ini`,
`requirements-dev.txt`) is frozen legacy at the tag `python-reference-v1`. Do
not change it. It stays as porting material (test cases and CRC vectors) until
the Rust port replaces it. Its contract-parity tests may fail against the
corrected contract. Do not fix them.

## Verification

Run the Stage 1 gate from the repository root. `akashic lint` v0.1.0 exits 0
also when the vault is invalid, so the gate also checks the printed verdict:

```bash
akashic lint --vault decoding-service/docs --strict | tee /dev/stderr | grep -q 'valid = true' && uv run scripts/check_contracts.py decoding-service
```
