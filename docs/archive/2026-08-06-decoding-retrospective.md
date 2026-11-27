---
id: evidence-2026-08-06-decoding-retrospective
title: "Retrospective: Add the Pix Decoding Service (2026-08-06)"
type: Evidence
status: archived
valid_from: 2026-08-06
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: relates_to
    target: ctx-decoding
  - type: relates_to
    target: evidence-2026-08-06-decoding-design
tags:
  - evidence
  - archive
  - decoding
  - retrospective
---
# Retrospective: Add the Pix Decoding Service

This node keeps the retrospective of the archived change
`add-pix-decoding-service` (2026-08-06). Local environment and test-runner
details are removed.

## What shipped

- The Decoding service: a contract-first service with one endpoint,
  `POST /decode/v1/pix-payloads`. It decodes Pix BR Codes strictly:
  - raw-ASCII EMV TLV;
  - CRC16-CCITT-FALSE;
  - Key Type detection (CPF and CNPJ check digits, phone, linear-time email,
    canonical EVP UUID version 4);
  - dynamic Mode with a Pix Key XOR a Location;
  - Problem Details with `DECODING_*` codes;
  - `X-Correlation-ID` accepted and echoed, with a generated fallback;
  - no persistence, and no Pix Payload or Pix Key in logs.
- 132 tests passed. A test asserted that the served OpenAPI document equals the
  contract file.
- Documentation: the Decoding RFC and ADR, the Decoding context links resolved,
  and the root agent-guidance gate lifted. The rule not to invent the Payment
  and Observability contexts stayed.
- Change records: proposal, design, specs (with dynamic Location scenarios),
  tasks (33 checked, with the council review group), plan, and verification.
  All checks passed.

## What went well

- Test-first slices held through the whole change. Each area recorded its
  red-to-green evidence.
- A multi-model council review found a contract-level blocker (the dynamic
  Location) that three earlier in-house review passes missed. The independent
  reviewers agreed. A maintainer decision resolved the scope.
- CRC correctness was anchored to externally verified known-answer vectors. An
  invented vector was disproved by recomputation before it could ship.
- Independent review loops ran until clean (6 passes) before the final
  verification.

## What to watch

- **Wire format.** A Pix BR Code is raw ASCII TLV with 2-digit decimal lengths.
  The first brief wrongly specified hex-encoded values, and review caught it.
  Future Pix work must use the constants module and the verified vectors, not
  memory.
- **Order strictness.** The non-descending tag rule (CRC exempt) can reject
  real-world payloads from non-conformant issuers. It is a follow-up if a real
  case appears.
- **Envelope limit.** Other implementations confirm the 512-character limit,
  but it was not read from the BCB manual.
- **Knowledge graph.** The generated graph stayed stale, because no rebuild
  script existed.

## Follow-ups

- The Payment context consumes the Decoded Instruction.
- Audit real-world issuer payloads for order and strictness violations.
- Verify the 512-character limit against the current BCB manual text.
- Restore the graph build script. (Later note: the generated graph was deleted
  instead. See [[adr-0004-retire-openspec-vault-topology]].)
