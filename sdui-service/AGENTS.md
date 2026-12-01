# AGENTS.md — sdui-service/

Guidance for the SDUI service.

## Boundary

This service owns the **sdui** bounded context: the Mobile Configuration, the
evaluated availability of each Feature, Screen composition, and Renderer
compatibility. It does not execute Payments. It does not interpret Pix
Payloads.

## Sources of truth

Read these before you change behavior:

- Glossary: `CONTEXT.md`. Use its terms in every document.
- Vault: `docs/`, an Akashic OKF v0.2 vault. The platform rules are in
  `../docs/AGENTS.md`.
  - Spec: `docs/specs/sdui-mobile-contract.md` (`rfc-sdui-001`). Its SHALL
    statements and Given/When/Then scenarios are the acceptance suite.
  - ADRs: `docs/adr/0001-typed-request-context-extraction.md`
    (`adr-sdui-001`) and `docs/adr/0002-static-json-runtime-source.md`
    (`adr-sdui-002`).
  - Diagrams: `docs/diagrams/` (Mermaid and Excalidraw sources, and
    `backend_sdui.png`, a render of `00-sdui-responsibility-boundary.mmd`).
    They are not vault nodes. Keep them in agreement with the spec.
  - Medium brief: `docs/medium/README.md`. The maintainers write the
    publications separately. The vault is their source.
- Contract: `contracts/openapi.yaml` (OpenAPI 3.2.0). It is the only interface
  of this service. The service serves it verbatim. A contract change and the
  spec change that explains it go in the same change.
- Platform context node: `../docs/contexts/ctx-sdui.md`.

Every Markdown file under `docs/` must be an OKF node, because the lint scans
all Markdown. A frontmatter relation must not target a node outside this vault.
Refer to a platform node in prose, with its path.

## Runtime resources

- `resources/configuration.json` and `resources/screens.json`: the published
  documents.
- `resources/compatibility-policy.json` and `resources/publication.json`: the
  compatibility policy and the publication times. Readiness also needs them to
  load and validate.
- `resources/assets/`: assets that the runtime reads. Architecture diagrams go
  in `docs/diagrams/`, not here.

## Gates

Run from the repository root. `akashic lint` exits 0 even when the vault is
invalid, so the gate also checks the printed verdict:

```bash
akashic lint --vault sdui-service/docs --strict | tee /dev/stderr | grep -q 'valid = true' && uv run scripts/check_contracts.py sdui-service --fixtures
```

`--fixtures` also checks the resources against the contract.

## Legacy implementation (frozen)

The Python implementation (`main.py`, `models.py`, `utils.py`, `_tests/`) is
frozen legacy, kept at the tag `python-reference-v1` as porting material. Do
not change it. Its tests, including the contract-parity tests, may fail
against the corrected contract. Do not fix them. The port implements the spec
and the contract, not the legacy code.
