---
id: ref-bacen-pix-dict
title: "BACEN Pix/DICT Canonical Reference"
type: Guide
status: active
valid_from: 2026-08-09
scope:
  system: pix-jsr-backend
  env: dev
relations: []
tags:
  - reference
  - bacen
  - pix
  - dict
  - canon
---
# BACEN Pix/DICT Canonical Reference

## Purpose

This node indexes the verbatim copies of the Brazilian Central Bank (BACEN) Pix
documentation that this repository treats as external canon. The Payment and
Decoding contexts cite these files as the reference for the Pix domain model.

## Location

The files are in the repository-root directory `reference/bacen/`. That
directory is outside the Akashic vault, so `akashic lint` does not scan the
files and their content stays unchanged.

## Edit rule

Never edit the content of these files. They are external documents. To correct
or update a file, fetch a newer upstream version, replace the file, and update
the Version and date in the table below.

## Documents

| File | Source document | Version | Lang | Source |
|---|---|---|---|---|
| `Resolution-BCB-1.md` | Resolution BCB 1/2020 — Pix Regulation (official EN translation) | 2020, consolidated as retrieved | EN | Wayback snapshot of bcb.gov.br PDF |
| `Manual-Operacional-DICT.md` | Manual Operacional do DICT | v8.4 (v8.5 announced, in force from 2026-09-01) | PT | bcb.gov.br PDF |
| `API-DICT-spec.json` | DICT API — OpenAPI 3.0.0 spec | 2.12.1 | EN | Extracted from Redocly-embedded spec, bcb.gov.br pix/api-dict |
| `FAQ-Participantes.md` | FAQ — Participantes do Pix (devolution topics) | as retrieved | PT | bcb.gov.br PDF |

The BACEN files keep their original languages.

## Retrieval and refresh

All files were fetched and converted on 2026-08-09 (PDF-to-Markdown conversion
for the PDF sources). To refresh a file:

1. Download the newest upstream document.
2. Convert it to the same format.
3. Replace the file in `reference/bacen/`.
4. Update the Version and date in the table above.

Do not hand-edit the content.
