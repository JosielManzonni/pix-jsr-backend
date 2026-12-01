---
id: rfc-decoding-001
title: "Pix Payload Decoding"
type: Architecture
status: active
valid_from: 2026-08-05
artifact: spec
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: depends_on
    target: adr-decoding-001
tags:
  - spec
  - decoding
  - pix
  - br-code
  - tlv
  - crc16
---
# Pix Payload Decoding

## Purpose

This spec defines how the Decoding context turns one Pix Payload into one
Decoded Instruction. A client sends a raw BR Code string. The service validates
it strictly and returns the normalized Pix Key or Location, the Mode, the
amount, the txid, the description, and the Merchant data. When a rule fails,
the service returns a Problem Details document with a stable `code`.

With this spec, an implementer in any language can build a decoder that gives
the same answer and the same `code` for every input. The Given/When/Then
scenarios are the acceptance suite for that implementation.

The rationale and the rejected alternatives are in [[adr-decoding-001]]. The
terms (BR Code, Pix Payload, Decoded Instruction, Payee, Pix Key, Key Type,
EVP, Mode, Location, Merchant) are defined in the Decoding glossary
(`decoding-service/CONTEXT.md`).

## Scope

This spec covers `POST /decode/v1/pix-payloads` and the Decoding part of the
operational probes `GET /health` and `GET /ready`. The contract is
`decoding-service/contracts/openapi.yaml`.

These platform rules also apply. This spec states only the Decoding-specific
parts of them:

- The Problem Details shape: platform ADR 0002
  (`docs/adr/0002-unified-problem-details.md`).
- The operational surface (probes, Correlation ID, W3C Trace Context,
  redaction, metrics port): platform ADR 0003
  (`docs/adr/0003-shared-operational-surface.md`) and the platform spec
  `docs/specs/operational-surface.md`.
- The contract-first boundaries: platform spec
  `docs/specs/contract-first-boundaries.md`.

Out of scope: payment creation, persistence, Location fetch, DICT lookup, and
transaction limits. Transaction limits are Payment rules.

## Sources

The constants come from these external specifications:

- BACEN "Manual de Padrões para Iniciação do Pix":
  <https://www.bcb.gov.br/acessoinformacao/legislacao_normativas/manual-de-padroes-para-iniciacao-do-pix>
- EMVCo "EMV QR Code Specification for Payment Systems" (QRCPS):
  <https://www.emvco.com/specifications/emv-qr-code/>

## Definitions

- **TLV field**: a 2-digit tag, a 2-digit decimal length, and then exactly
  that number of raw ASCII value characters. The payload has no hex encoding.
- **Level**: one flat chain of TLV fields. The payload is the top level. The
  values of tag 26 (Merchant Account Information) and tag 62 (Additional Data
  Field) are nested levels.
- **Known tags**: top level `00`, `01`, `26`, `52`, `53`, `54`, `58`, `59`,
  `60`, `61`, `62`, `63`. In tag 26: `00`, `01`, `02`, `25`. In tag 62: `05`.
- **Printable ASCII**: the characters from `0x20` to `0x7E`, inclusive.

| Tag | Meaning | Response member |
|---|---|---|
| `00` | Payload Format Indicator | none |
| `01` | Point of Initiation Method | `mode` |
| `26.00` | GUI, `BR.GOV.BCB.PIX` | none |
| `26.01` | Pix Key of the Payee | `key`, `key_type` |
| `26.02` | Description | `description` |
| `26.25` | Location (dynamic only) | `location` |
| `52` | Merchant Category Code | `mcc` |
| `53` | Transaction currency | none |
| `54` | Transaction amount | `amount` |
| `58` | Country code | none |
| `59` | Merchant name | `merchant_name` |
| `60` | Merchant city | `merchant_city` |
| `61` | Postal code | none |
| `62.05` | txid | `txid` |
| `63` | CRC16 | `crc_valid` |

## Requirements

### Requirement: Decode a valid Pix BR Code payload

The service SHALL accept a raw Pix Payload and return `200` with a Decoded
Instruction. The instruction SHALL contain EITHER the Pix Key of the Payee with
its detected Key Type (`cpf`, `cnpj`, `phone`, `email`, `evp`), OR a Location
carried in tag 26.25. It SHALL also contain the Mode (`static` or `dynamic`),
the optional amount (a string with 2 decimal places), the optional txid, the
optional description, the Merchant name, the Merchant city, the optional MCC,
and `crc_valid`.

For a Location-based dynamic instruction, `key` and `key_type` SHALL be `null`
and `location` SHALL be the raw tag 26.25 value. The service SHALL NOT fetch,
parse, or validate the Location. Each optional member that the payload does not
carry SHALL be `null`. The service SHALL return the value of each member exactly
as the payload carries it, without trimming or case changes.

`crc_valid` SHALL always be `true` on a `200` response, because a payload with
an invalid CRC never gets a `200` response. Decoding SHALL never create or
persist a payment.

#### Scenario: Valid dynamic BR Code

- **Given** a well-formed dynamic BR Code payload with a valid CRC16, the Pix
  GUI, currency BRL, and exactly one Payee source: a recognized Pix Key in tag
  26.01 or a non-empty Location in tag 26.25
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `200` and the body is the Decoded Instruction
- **And** the `mode` is `dynamic` and the `txid` is the one that the payload
  carries

#### Scenario: Valid dynamic BR Code with a location

- **Given** a well-formed dynamic BR Code payload with a valid CRC16 and a
  non-empty tag 26.25 but no tag 26.01
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `200` and the `mode` is `dynamic`
- **And** `key` and `key_type` are `null` and `location` equals the raw tag
  26.25 value

#### Scenario: Valid static BR Code

- **Given** a well-formed static BR Code payload (Point of Initiation `11` or
  absent) with a valid CRC16
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `200` and the `mode` is `static`

#### Scenario: Static requires a key and ignores a location

- **Given** a static BR Code payload that carries tag 26.01
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `200` with `key` set and `location` `null`, also
  when tag 26.25 is present

#### Scenario: A successful response always has crc_valid true

- **Given** any payload that the service decodes with `200`
- **When** the client reads the body
- **Then** `crc_valid` is `true`

#### Scenario: Known vector decodes as a static phone key

- **Given** the payload of the CRC vector `B659` (see the CRC requirement)
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `200`, the `mode` is `static`, the `key_type` is
  `phone`, and the `txid` is `PIXMP0001`

#### Scenario: Known vector decodes as a dynamic location

- **Given** the payload of the CRC vector `2D75`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `200` and the `mode` is `dynamic`
- **And** `key` and `key_type` are `null`, `location` is
  `bitsorbyte.com.br/login`, and `txid` is `***`

### Requirement: Validation order

The service SHALL apply the checks in this order. It SHALL stop at the first
check that fails and return `422` with the `code` of that check. Thus a payload
with more than one defect always gets the `code` of the earliest failing step.

| Step | Check | `code` on failure |
|---|---|---|
| 1 | Envelope: the payload has more than 512 characters. | `DECODING_PAYLOAD_TOO_LONG` |
| 2 | The payload is empty. | `DECODING_MALFORMED_TLV` |
| 3 | TLV structure of the top level, then of tag 26, then of tag 62. | `DECODING_MALFORMED_TLV` |
| 4 | Charset: every value at every level is printable ASCII. | `DECODING_INVALID_CHARSET` |
| 5 | Tag 63 (CRC) is present. | `DECODING_MISSING_MANDATORY_FIELD` |
| 6 | The CRC16 matches. | `DECODING_CRC_MISMATCH` |
| 7 | Mandatory fields are present. | `DECODING_MISSING_MANDATORY_FIELD` |
| 8 | Field value rules. | `DECODING_INVALID_PAYLOAD` or `DECODING_UNSUPPORTED_CURRENCY` |
| 9 | Mode, amount, txid, and the Pix Key or Location rule. | `DECODING_INVALID_PAYLOAD` or `DECODING_MISSING_MANDATORY_FIELD` |
| 10 | Pix Key format detection. | `DECODING_INVALID_KEY` |

The 512-character envelope check (step 1) SHALL run before the printable-ASCII
check (step 4). The length is the number of characters of the `payload` string.
The charset check (step 4) SHALL run before the CRC check (step 6), so that a
non-ASCII character never reaches the CRC computation.

#### Scenario: Length is checked before charset

- **Given** a payload of 513 characters that contains the character `0x7F`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422`
- **And** the `code` is `DECODING_PAYLOAD_TOO_LONG`, not
  `DECODING_INVALID_CHARSET`

#### Scenario: A payload of exactly 512 characters passes the envelope check

- **Given** a payload of exactly 512 characters
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the `code` is not `DECODING_PAYLOAD_TOO_LONG`

#### Scenario: Charset is checked before the CRC

- **Given** a well-formed payload with a Merchant name that contains `0x7F`
  and an incorrect CRC
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422` and the `code` is `DECODING_INVALID_CHARSET`

#### Scenario: Empty payload

- **Given** the payload `""`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422` and the `code` is `DECODING_MALFORMED_TLV`

### Requirement: TLV structure

The service SHALL parse each level as one flat TLV chain. It SHALL return
`DECODING_MALFORMED_TLV` when, at any level:

- fewer than 4 characters remain where a tag and a length must start;
- the tag or the length is not exactly two ASCII digits `0` to `9` (other
  Unicode digits are not digits here);
- the length runs past the end of the level;
- a known tag of that level occurs more than once;
- a tag is numerically lower than the tag before it. Equal tags are allowed
  (an unknown tag can repeat). At the top level, tag 63 is exempt from this
  comparison, so an unknown tag such as `64` can come before it.

At the top level, tag 63 SHALL have the exact form `6304` followed by exactly 4
uppercase hex characters (`[0-9A-F]{4}`), and it SHALL be the last field. A
different length, lowercase hex, or any character after the CRC SHALL give
`DECODING_MALFORMED_TLV`.

The service SHALL ignore unknown tags at every level after the structure and
charset checks. An absent tag 26 or tag 62 is an empty level.

#### Scenario: Malformed TLV

- **Given** a payload that cannot be parsed as an EMV TLV chain (a truncated
  field or an invalid length), for example `5A02ab`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422`
- **And** the `code` is `DECODING_MALFORMED_TLV`

#### Scenario: Descending tags are malformed

- **Given** a payload in which tag `59` comes before tag `58`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422` and the `code` is `DECODING_MALFORMED_TLV`

#### Scenario: CRC field is not last

- **Given** a payload with a field after the `6304` CRC field
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422` and the `code` is `DECODING_MALFORMED_TLV`

### Requirement: Charset

Every field value at the top level, in tag 26, and in tag 62 SHALL be printable
ASCII. The check SHALL include each occurrence of a repeated unknown tag. A
value with another character SHALL give `DECODING_INVALID_CHARSET`.

#### Scenario: Non-printable character in a value

- **Given** a well-formed payload whose Merchant name contains the character
  `0x7F`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422` and the `code` is `DECODING_INVALID_CHARSET`

### Requirement: CRC16-CCITT-FALSE

The service SHALL compute the CRC with CRC16-CCITT-FALSE:

| Parameter | Value |
|---|---|
| Width | 16 bits |
| Polynomial | `0x1021` |
| Initial value | `0xFFFF` |
| Input reflection | none (MSB first) |
| Output reflection | none |
| Final XOR | `0x0000` |
| Output | 4 uppercase hex characters, zero-padded |
| Catalogue check value of `123456789` | `29B1` |

The CRC scope SHALL be the ASCII bytes of the whole payload, INCLUDING the
literal tag and length characters `6304`, and EXCLUDING only the last 4 CRC
characters. The computed value SHALL equal the last 4 characters of the
payload. A different value SHALL give `DECODING_CRC_MISMATCH`. The
implementation SHALL NOT depend on a platform or library CRC routine whose
parameters are not stated. It SHALL produce these known-answer vectors.

These vectors come from the frozen reference implementation at the tag
`python-reference-v1`. In each one, the last 4 characters are the expected CRC
of the characters before them. They check the CRC routine. Only `B659` and
`2D75` are also complete decode examples. The others can fail a later
validation step.

| CRC | What the input covers |
|---|---|
| `A5C7` | Dynamic, EVP key, amount `12.30`, txid `NFeTEST0001`, no tag 60. |
| `F1E4` | The same as `A5C7`, but the txid is `***`. |
| `90CA` | The same as `F1E4`, but with no amount (tag 54 absent). |
| `B659` | Static, phone key, description, amount `5.00`, postal code (tag 61), txid `PIXMP0001`. Recomputed: the published value `325F` did not match the input. |
| `9182` | Static, EVP key, description, tag 54 value `0.0`, txid `***`. |
| `2D75` | Dynamic, Location `bitsorbyte.com.br/login` (tag 26.25), no Pix Key, txid `***`. |

The inputs, one per line, without line breaks inside a vector (two inputs
contain space characters):

```text
A5C7: 00020101021226580014br.gov.bcb.pix013671d6c6e1-64ea-4a11-9560-a10870c40ca2520400005303986540512.305802BR5912COMPANY1DATA62150511NFeTEST00016304A5C7
F1E4: 00020101021226580014br.gov.bcb.pix013671d6c6e1-64ea-4a11-9560-a10870c40ca2520400005303986540512.305802BR5912COMPANY1DATA62070503***6304F1E4
90CA: 00020101021226580014br.gov.bcb.pix013671d6c6e1-64ea-4a11-9560-a10870c40ca25204000053039865802BR5912COMPANY1DATA62070503***630490CA
B659: 00020101021126690014br.gov.bcb.pix0114+55279957710220229Doacao Livre / QRCODE - PYPIX52040000530398654045.005802BR5905Teste6009Cariacica61082914861362130509PIXMP00016304B659
9182: 00020101021126910014br.gov.bcb.pix0136b5fe1edc-d108-410f-b966-eccaaca75e4f0229Doacao Livre / QRCODE - PYPIX52040000530398654030.05802BR5921Cleiton Leonel Creton6009Cariacica62070503***63049182
2D75: 00020101021226450014br.gov.bcb.pix2523bitsorbyte.com.br/login5204000053039865802BR5916TESOURO NACIONAL6008BRASILIA62070503***63042D75
```

The prefix `<CRC>: ` is a label and is not part of the input.

#### Scenario: CRC16 mismatch

- **Given** a BR Code payload whose CRC does not match the computed CRC16
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422`
- **And** the `code` is `DECODING_CRC_MISMATCH`

#### Scenario: Known-answer vectors

- **Given** each vector input in the table above, without its last 4
  characters
- **When** the CRC routine computes the CRC of its ASCII bytes
- **Then** the result is the CRC of that vector

#### Scenario: Missing CRC field

- **Given** a well-formed payload without tag 63
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422` and the `code` is
  `DECODING_MISSING_MANDATORY_FIELD`

### Requirement: Mandatory fields

After the CRC check, the service SHALL check the presence of these fields, in
this order, and SHALL return `DECODING_MISSING_MANDATORY_FIELD` for the first
one that is absent:

1. Tag `00`.
2. Tag `26`.
3. Tag `26.00`.
4. Tag `26.01` or tag `26.25` (at least one of the two).
5. Tags `53`, `58`, `59`, and `60`, in this order.

#### Scenario: Missing mandatory field

- **Given** a payload without a mandatory field (for example the Merchant
  Account Information, tag 26, or the CRC field)
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422`
- **And** the `code` is `DECODING_MISSING_MANDATORY_FIELD`

#### Scenario: Dynamic with neither key nor location

- **Given** a dynamic BR Code payload with neither tag 26.01 nor tag 26.25
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422`
- **And** the `code` is `DECODING_MISSING_MANDATORY_FIELD`

### Requirement: Field value rules

After the presence checks, the service SHALL check these value rules, in this
order:

1. Tag `00` is `01`. Otherwise `DECODING_INVALID_PAYLOAD`.
2. Tag `59` is not empty and has at most 25 characters. Otherwise
   `DECODING_INVALID_PAYLOAD`.
3. Tag `60` is not empty and has at most 15 characters. Otherwise
   `DECODING_INVALID_PAYLOAD`.
4. Tag `26.02`, when present, has at most 72 characters. Otherwise
   `DECODING_INVALID_PAYLOAD`.
5. Tag `52`, when present, is exactly 4 digits (`^\d{4}$`). Otherwise
   `DECODING_INVALID_PAYLOAD`.
6. Tag `53` is `986` (BRL). Otherwise `DECODING_UNSUPPORTED_CURRENCY`.
7. Tag `58` is `BR`. Otherwise `DECODING_INVALID_PAYLOAD`.
8. Tag `26.00` is `BR.GOV.BCB.PIX`, compared without regard to letter case.
   Otherwise `DECODING_INVALID_PAYLOAD`.

#### Scenario: Non-BRL currency

- **Given** a payload whose transaction currency is not `986`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422`
- **And** the `code` is `DECODING_UNSUPPORTED_CURRENCY`

#### Scenario: Invalid Payload Format Indicator

- **Given** a well-formed payload with a valid CRC whose tag `00` is `02`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422` and the `code` is `DECODING_INVALID_PAYLOAD`

#### Scenario: Lowercase GUI is accepted

- **Given** a valid payload whose tag 26.00 is `br.gov.bcb.pix`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `200`

### Requirement: Mode, amount, txid, and Payee source

After the value rules, the service SHALL apply these rules, in this order:

1. **Mode.** Tag `01` absent or `11` gives `static`. Tag `01` equal to `12`
   gives `dynamic`. Any other value gives `DECODING_INVALID_PAYLOAD`.
2. **Amount.** Tag `54`, when present, SHALL match `^\d{1,10}\.\d{2}$`: 1 to
   10 integer digits, a `.`, and exactly 2 decimal digits. Otherwise
   `DECODING_INVALID_PAYLOAD`.
3. **txid presence.** A dynamic payload without tag `62.05` gives
   `DECODING_MISSING_MANDATORY_FIELD`.
4. **txid format.** A present tag `62.05`, in either Mode, SHALL have 1 to 25
   characters from `[a-zA-Z0-9*]`. Otherwise `DECODING_INVALID_PAYLOAD`.
5. **Payee source, static.** A static payload without tag 26.01 gives
   `DECODING_MISSING_MANDATORY_FIELD`. When tag 26.01 is present, the service
   SHALL use it as `key` and SHALL ignore tag 26.25.
6. **Payee source, dynamic.** A dynamic payload with both tag 26.01 and tag
   26.25 gives `DECODING_INVALID_PAYLOAD`. A dynamic payload with only tag
   26.25 and an empty value gives `DECODING_INVALID_PAYLOAD`.

The amount range is intentional. Decoding SHALL accept any amount that the
EMV format allows, from `0.00` up to `9999999999.99`. Decoding SHALL NOT apply
a minimum, a maximum, or a non-zero rule. Transaction bounds are Payment rules.

#### Scenario: Zero amount is accepted

- **Given** a valid payload whose tag 54 is `0.00`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `200` and `amount` is `0.00`

#### Scenario: Ten integer digits are accepted

- **Given** a valid payload whose tag 54 is `9999999999.99`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `200` and `amount` is `9999999999.99`

#### Scenario: Amount without two decimals is rejected

- **Given** a valid payload whose tag 54 is `0.0`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422` and the `code` is `DECODING_INVALID_PAYLOAD`

#### Scenario: Dynamic without txid

- **Given** a dynamic payload with a valid CRC and no tag 62.05
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422` and the `code` is
  `DECODING_MISSING_MANDATORY_FIELD`

#### Scenario: Dynamic with both key and location

- **Given** a dynamic BR Code payload that carries both tag 26.01 and tag 26.25
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422`
- **And** the `code` is `DECODING_INVALID_PAYLOAD`

#### Scenario: Dynamic with empty location and no key

- **Given** a dynamic BR Code payload with an empty tag 26.25 and no tag 26.01
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422`
- **And** the `code` is `DECODING_INVALID_PAYLOAD`

### Requirement: Pix Key detection

When the payload carries a Pix Key, the service SHALL detect its Key Type with
these rules, in this order. The first rule whose shape matches decides the
result. When the shape matches but the structure check fails, the result is
`DECODING_INVALID_KEY`. The service does not try the next rule.

1. **CPF**: exactly 11 digits. The two mod-11 check digits are valid (weights
   10 to 2, then 11 to 2; a remainder below 2 gives 0, otherwise 11 minus the
   remainder). A key with 11 equal digits is invalid.
2. **CNPJ**: exactly 14 digits. The two mod-11 check digits are valid
   (weights `5 4 3 2 9 8 7 6 5 4 3 2`, then `6 5 4 3 2 9 8 7 6 5 4 3 2`; same
   remainder rule). A key with 14 equal digits is invalid.
3. **Phone**: `+55` followed by exactly 11 digits (`^\+55\d{11}$`).
4. **Email**: exactly one `@`, a non-empty part before it, and a non-empty
   part after it that contains at least one `.`.
5. **EVP**: the hyphenated 36-character UUID text (8-4-4-4-12 hex digits) of
   a version-4 UUID with the RFC 4122 variant. Letter case is not significant.
   Compact, brace, and URN forms are invalid.

A key that matches no rule SHALL give `DECODING_INVALID_KEY`.

#### Scenario: Invalid Pix key

- **Given** a payload whose Pix Key does not match any recognized key format
  (CPF, CNPJ, phone, email, or EVP), for example `notakey!`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422`
- **And** the `code` is `DECODING_INVALID_KEY`

#### Scenario: CPF with wrong check digits

- **Given** a valid payload whose Pix Key is 11 digits with wrong check digits
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422` and the `code` is `DECODING_INVALID_KEY`

### Requirement: Error responses

Each error response SHALL be a Problem Details document with the media type
`application/problem+json`, in the platform shape (platform ADR 0002). The
members `type`, `title`, `status`, `detail`, `code`, and `correlationId` SHALL
be present. The service does not send `instance` or `errors`. The `code` SHALL
be a value of the `DecodeErrorCode` enum of the contract. The `type` SHALL be
`https://openpix.dev/problems/` followed by the `code` in lowercase with `_`
replaced by `-`. The `detail` SHALL NOT contain the payload or any part of it.

The status mapping SHALL be:

- `400` with `CONTEXT_INVALID_REQUEST` when the request is not usable: the
  body is missing or is not JSON, the body is not an object, `payload` is
  missing or is not a string, the body has a member other than `payload`, or
  the `X-Correlation-ID` header of the decode operation is empty or longer
  than 128 characters.
- `422` with a `DECODING_*` code when the Pix Payload fails strict
  validation.
- `503` with `DECODING_NOT_READY` from `GET /ready` only.

| `code` | Status | `title` |
|---|---|---|
| `DECODING_PAYLOAD_TOO_LONG` | `422` | `Payload too long` |
| `DECODING_INVALID_CHARSET` | `422` | `Invalid character set` |
| `DECODING_MALFORMED_TLV` | `422` | `Malformed TLV` |
| `DECODING_CRC_MISMATCH` | `422` | `CRC mismatch` |
| `DECODING_MISSING_MANDATORY_FIELD` | `422` | `Missing mandatory field` |
| `DECODING_UNSUPPORTED_CURRENCY` | `422` | `Unsupported currency` |
| `DECODING_INVALID_KEY` | `422` | `Invalid Pix key` |
| `DECODING_INVALID_PAYLOAD` | `422` | `Invalid payload` |
| `DECODING_NOT_READY` | `503` | `Service not ready` |
| `CONTEXT_INVALID_REQUEST` | `400` | `Invalid request context` |

Note: the `400` for an invalid `X-Correlation-ID` header comes from the
contract parameter limits (1 to 128 characters). This is the existing mapping.
The platform operational-surface spec does not change it.

#### Scenario: Payload too long

- **Given** a payload of 513 characters
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `422` and the `code` is `DECODING_PAYLOAD_TOO_LONG`
- **And** the `type` is
  `https://openpix.dev/problems/decoding-payload-too-long`

#### Scenario: Each DECODING code has a consistent document

- **Given** a payload that fails with one `DECODING_*` code of the table
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the media type is `application/problem+json`
- **And** `status` is `422`, `title` is the title of that code in the table,
  and `type` is derived from the `code`
- **And** `correlationId` is not empty

#### Scenario: CRC problem type is exact

- **Given** a payload with an incorrect CRC
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the `type` is `https://openpix.dev/problems/decoding-crc-mismatch`

#### Scenario: Missing payload member

- **Given** a request body `{}`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `400` and the `code` is `CONTEXT_INVALID_REQUEST`

#### Scenario: Payload is not a string

- **Given** a request body `{"payload": 123}`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `400` and the `code` is `CONTEXT_INVALID_REQUEST`

#### Scenario: Correlation ID too long on the decode operation

- **Given** a decode request with an `X-Correlation-ID` value of 200
  characters
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `400` and the `code` is `CONTEXT_INVALID_REQUEST`
- **And** the `correlationId` and the `X-Correlation-ID` response header are a
  generated value, not the client value

### Requirement: Correlation across the boundary

The service SHALL accept `X-Correlation-ID` (header names are not case
sensitive) and SHALL return the effective Correlation ID in the
`X-Correlation-ID` response header of every response. A Problem Details body
SHALL carry the same value in `correlationId`. When the header is absent, the
service SHALL generate a new unique value. The service SHALL NOT echo an
invalid client value. The `200` Decoded Instruction body has no
`correlationId` member.

The service makes no outgoing call. When `traceparent` is absent or invalid,
the service SHALL start a new trace. It SHALL NOT reject a request because of
`traceparent` or `tracestate`.

#### Scenario: Client-provided correlation id

- **Given** a request that carries `X-Correlation-ID: abc-123`
- **When** the payload is invalid and the service rejects it
- **Then** the Problem Details body contains `correlationId: abc-123`
- **And** the response carries the same Correlation ID in its header

#### Scenario: Correlation id on a request-shape error

- **Given** a request with the body `{}` and `X-Correlation-ID: abc-123`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `400`, `correlationId` is `abc-123`, and the
  response header `X-Correlation-ID` is `abc-123`

#### Scenario: Generated correlation id on success

- **Given** a valid payload and no `X-Correlation-ID` header
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `200`
- **And** the response header `X-Correlation-ID` contains a generated value

#### Scenario: Invalid traceparent starts a new trace

- **Given** a valid decode request with
  `traceparent: 00-00000000000000000000000000000000-00f067aa0ba902b7-01`
- **When** a client POSTs it to `/decode/v1/pix-payloads`
- **Then** the response is `200`
- **And** the service starts a new trace

### Requirement: Operational probes

The service SHALL declare and serve `GET /health` and `GET /ready` as the
platform operational-surface spec defines. Decoding has no runtime
dependency, so it SHALL be ready when its startup is complete. Before that, `GET
/ready` SHALL answer `503` with a Problem Details document whose `code` is
`DECODING_NOT_READY` and whose `type` is
`https://openpix.dev/problems/decoding-not-ready`. Metrics SHALL use a separate
port. The contract declares no metrics path.

#### Scenario: Liveness

- **Given** a running Decoding service
- **When** a client sends `GET /health` without credentials
- **Then** the response is `200` with the body `{"status":"ok"}`

#### Scenario: Decoding is ready after startup

- **Given** a Decoding service that completed its startup
- **When** a client sends `GET /ready`
- **Then** the response is `200` with the body `{"status":"ready"}`

#### Scenario: Decoding is not ready during startup

- **Given** a Decoding service that has not completed its startup
- **When** a client sends `GET /ready`
- **Then** the response is `503`
- **And** the `code` is `DECODING_NOT_READY` and the `title` is
  `Service not ready`

### Requirement: Boundary discipline

The service MUST expose no payment-creation or persistence behavior. No log
entry, metric, or trace span SHALL contain a Pix Payload or a Pix Key, for a
valid or an invalid payload. A log entry or a span SHALL use the route
template, not the request path. The OpenAPI contract at
`decoding-service/contracts/openapi.yaml` is the only interface of the service.
A Pix Payload is untrusted input. The service SHALL validate it strictly before
it uses any value. Examples in the contract and in the docs SHALL NOT contain
real Pix Keys or personal data.

#### Scenario: Payload not logged

- **Given** a request with a BR Code payload
- **When** the service processes it (valid or invalid)
- **Then** no log record contains the payload string or its Pix Key

#### Scenario: Contract ownership

- **Given** the Decoding service contract
- **Then** it is served from `decoding-service/contracts/openapi.yaml`
- **And** it references no internal model or table of another service

### Requirement: Contract parity

The service SHALL publish its OpenAPI description at `GET /openapi.json`. The
published description SHALL be equal, as data, to
`decoding-service/contracts/openapi.yaml`. The service SHALL NOT generate the
description from code, and SHALL NOT add, remove, or change any member.

#### Scenario: The published description is the contract

- **Given** a running service
- **When** a client sends `GET /openapi.json`
- **Then** the response status is `200`
- **And** the parsed body is equal to the parsed
  `decoding-service/contracts/openapi.yaml`

### Requirement: Additive evolution

A change to the contract SHALL be additive in the same public version: a new
optional member, a new operation, or a new enum value. A breaking change SHALL
need a new public version of the path. A client SHALL handle an unknown value
of `key_type`, `mode`, or `code` safely.

#### Scenario: A client meets a new code value

- **Given** a client built against an earlier contract version
- **When** the service returns a `code` that the client does not know
- **Then** the client still reads `status`, `title`, and `correlationId`
