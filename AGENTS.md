# AGENTS.md

Agentic coding guidance for this repository. The source of truth for the Rust
port is the set of Akashic OKF v0.2 vaults and the OpenAPI contracts listed
below. Read the relevant vault before you change any behavior or contract.

## Bounded contexts

Each bounded context has its own vault, glossary, spec, contract, and Stage 1
command. Run every command from the repository root.

| Context | Vault | Glossary | Spec | Contract |
|---|---|---|---|---|
| platform | `docs/` | `CONTEXT-MAP.md` | `docs/specs/contract-first-boundaries.md`, `docs/specs/operational-surface.md` | none (owns the conventions) |
| sdui | `sdui-service/docs/` | `sdui-service/CONTEXT.md` | `sdui-service/docs/specs/sdui-mobile-contract.md` | `sdui-service/contracts/openapi.yaml` |
| decoding | `decoding-service/docs/` | `decoding-service/CONTEXT.md` | `decoding-service/docs/specs/pix-payload-decoding.md` | `decoding-service/contracts/openapi.yaml` |
| payment | `payment-service/docs/` | `payment-service/CONTEXT.md` | `payment-service/docs/specs/payment-lifecycle.md` | `payment-service/contracts/openapi.yaml` |
| observability | none | none | `docs/specs/operational-surface.md` | none |

Observability is a documented boundary only. Every service implements the
shared operational surface (platform ADR 0003). Do not create an observability
service and do not invent its behavior.

Stage 1 commands:

| Context | Stage 1 command |
|---|---|
| platform | `akashic lint --vault docs --strict \| grep -q 'valid = true'` |
| sdui | `akashic lint --vault sdui-service/docs --strict \| grep -q 'valid = true' && uv run scripts/check_contracts.py sdui-service --fixtures` |
| decoding | `akashic lint --vault decoding-service/docs --strict \| grep -q 'valid = true' && uv run scripts/check_contracts.py decoding-service` |
| payment | `akashic lint --vault payment-service/docs --strict \| grep -q 'valid = true' && uv run scripts/check_contracts.py payment-service` |

`akashic lint` v0.1.0 exits 0 even when the vault is invalid. Always check
that the output contains `valid = true`.

## Source of truth

- The vaults hold the decisions (`adr/`) and the behavioral specs (`specs/`).
  The spec scenarios (Given/When/Then) are the acceptance suite for the Rust
  port.
- The platform vault `docs/` holds only cross-service content: context nodes,
  platform ADRs and specs, concepts, guides, the archive, and tickets. See
  `docs/AGENTS.md` for the vault rules.
- Each service owns its contract. A contract change belongs to that service and
  must agree with its spec.
- The root `CONTEXT-MAP.md` and the `<service>/CONTEXT.md` glossaries define the
  terms. Use them in every document.
- The BACEN Pix/DICT canon is in `reference/bacen/`. Never edit it.

## Rules

- Respect service ownership and contract-first boundaries: the only interface
  between services is the OpenAPI contracts.
- A frontmatter relation never crosses vaults. Link across vaults in prose.
- Any architectural change updates the decision node, its relations, and the
  related contract in the same change. Mark a replaced decision `superseded`.
  Do not delete it.
- Do not invent behavior that no spec defines.

## Python freeze

- The Python implementation is frozen legacy at the local tag
  `python-reference-v1` (commit `79c6df4`). Use it only as porting material,
  for example its test cases and CRC vectors.
- Do not change any Python source or test file. The Rust port replaces them,
  and they are deleted after the port passes the corrected specs.
- The frozen Python contract-parity tests may fail against the corrected
  contracts. This is expected. Do not update them.
- Freeze check: `git diff --quiet 79c6df4 -- '*.py' ':!scripts/'`. The check
  uses the commit, because the tag exists only in the local repository.

## Workflow

1. **Inspect** the relevant vault, glossary, and contract before you change
   anything.
2. **Plan** the minimal bounded change within one context.
3. **Change** only that scope. Do not touch unrelated code.
4. **Verify** with the Stage 1 command of each touched context. Before a
   delivery, run the full gate. The pre-commit hooks contain it:

   ```bash
   pre-commit run --all-files
   ```

   The hooks run the strict lint of the four vaults, the contract and fixture
   check, the Python freeze check, file hygiene, `ruff` on `scripts/`, and a
   secret scan of the staged changes.

## Local tooling

- `akashic` (vault lint and index), `uv` (runs `scripts/check_contracts.py`
  with inline dependencies), and `pre-commit` must be installed locally.
  Install the hooks once: `uv tool install pre-commit && pre-commit install`.
- `akashic vault reindex` rebuilds the local vault index at
  `.akashic/vault_index.db`. Git ignores `.akashic/`.
- CI: `.github/workflows/gate.yml` runs the job `gate` on every pull request
  and on every push to `main`. The job runs `pre-commit run --all-files` and a
  `gitleaks` scan of the full history. `main` requires the `gate` check.
- Secret scan exceptions: `.gitleaks.toml` allows UUIDs (Pix random keys).
  `.gitleaksignore` lists reviewed false positives by fingerprint.
