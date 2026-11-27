---
id: ticket-07-sdui-fixtures
title: "07 — SDUI fixtures match the corrected contract"
type: Architecture
status: resolved
valid_from: 2026-11-27
artifact: ticket
lane_type: chore
scope:
  system: pix-jsr-backend
  env: dev
relations:
  - type: supported_by
    target: ../../specs/pre-port-spec-correction.md
  - type: depends_on
    target: ./06-sdui-vault-contract.md
tags:
  - ticket
  - pre-port-spec-correction
---

# 07 — SDUI fixtures match the corrected contract

**What to build:** The published SDUI documents satisfy the corrected contract and the pre-publication reference check, so the Rust port starts from valid data. The Mobile Configuration gains the `tap2transfer` Feature (visible, disabled, with a safe disabled message, requiring `TAP2TRANSFER`), and `pix_nfc` requires `PIX_NFC`. Every `featureId` on every Screen resolves to a Feature. A server-only compatibility policy for the `android` platform provides the minimum supported build, minimum supported version, and store URL. Server-side publication metadata gives each published document its `publishedAt` time without adding it to any response body.

**Blocked by:** `./06-sdui-vault-contract.md`

**Allowed paths:** `sdui-service/resources/configuration.json`, `sdui-service/resources/screens.json`, `sdui-service/resources/compatibility-policy.json`, `sdui-service/resources/publication.json`

**Stage 1 test:** `uv run scripts/check_contracts.py sdui-service --fixtures`

**Status:** done

- [x] The configuration and screen documents validate against `AppConfiguration` and `Screen` in the corrected contract.
- [x] Every Screen `featureId` resolves to a Feature in the Mobile Configuration.
- [x] `tap2transfer` has `visible: true`, `enabled: false`, a `disabledMessage`, a presentation, and `requiredCapabilities: [TAP2TRANSFER]`.
- [x] `pix_nfc` has `requiredCapabilities: [PIX_NFC]`. `pix_qr` has no required Capability.
- [x] The compatibility policy holds `minimumSupportedBuild`, `minimumSupportedVersion`, and `storeUrl` for `android`, and no response schema references it.
- [x] The publication metadata holds an RFC 3339 UTC `publishedAt` for the configuration document and for each Screen.
- [x] No Python source file changes.
- [x] The Stage 1 test exits 0.

## Verification Evidence

- **Command**: `uv run scripts/check_contracts.py sdui-service --fixtures`
- **Before**: `featureId 'tap2transfer' has no Feature in resources/configuration.json` (exit 1).
- **After**: `PASSED: 1 service(s): sdui-service` (exit 0).
- **Features**: `pix_qr` has no required Capability; `pix_nfc` requires `PIX_NFC`; `tap2transfer` is visible, disabled, has a `disabledMessage` and a presentation, and requires `TAP2TRANSFER`.
- **Server-only data**: `compatibility-policy.json` (`android`: build `10000`, version `1.3.0`, store URL) and `publication.json` (`publishedAt` for the configuration and `pix_home`); `grep` finds no reference to either file or to `publishedAt` in the contract.
- **Freeze**: `git diff --quiet python-reference-v1 -- '*.py' ':!scripts/'` exits 0.
- **Verification Gate**: `VERDICT: PASSED`.
