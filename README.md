# AirTag Network Architecture Lab

A developer-focused **educational simulation** of a crowdsourced Bluetooth finding network. Explore low-power discovery, observer devices, encrypted location reports, relay boundaries, and owner-side decryption.

> **Scope:** This is not an AirTag implementation. It does not scan for AirTags, access device location, connect to Apple's Find My network, or reproduce Apple's proprietary protocols or cryptography. All identities, keys, and coordinates are synthetic.

## Quick start

Requirements: Node.js 20+ and npm.

```bash
npm ci
npm run demo
npm test
npm run lint
npm run build
```

The project uses Node.js built-ins only; there are no runtime or development dependencies.

## Repository map

- `src/crypto.js` — synthetic rotating lookup token and hybrid encryption helpers.
- `src/report.js` — validated synthetic location report creation and owner-side decryption.
- `src/run-demo.js` — end-to-end local demonstration.
- `test/report.test.js` — encryption, tampering, wrong-key, validation, and token-boundary tests.
- `docs/architecture.md` — system boundaries, sequence, and explicit simplifications.
- `docs/security-and-privacy.md` — threat model, demonstrated controls, and production gaps.
- `docs/fact-check.md` — product-fact boundaries and primary references.
- `article/medium-draft.md` — developer-oriented article draft.
- `diagrams/architecture.mmd` — architecture diagram source.

## What the simulation demonstrates

1. A synthetic lookup token is derived with HMAC-SHA-256 and a configurable time window.
2. A report payload is encrypted with a fresh AES-256-GCM content key.
3. The content key is wrapped for the owner using RSA-OAEP with SHA-256.
4. The relay-visible report contains the encrypted envelope, not plaintext coordinates.
5. The owner decrypts and authenticates the report. Tampering and wrong keys fail.

**These are generic teaching choices, not claims about Apple's implementation.** The 15-minute default is a configurable simulator parameter, not an AirTag identifier-rotation claim.

## Architecture at a glance

```mermaid
sequenceDiagram
  participant B as Beacon (conceptual)
  participant O as Observer (synthetic)
  participant R as Relay (conceptual)
  participant C as Owner
  B->>O: BLE advertisement (not implemented)
  O->>O: Estimate observer location (synthetic input)
  O->>O: Encrypt report for owner
  O->>R: Opaque encrypted envelope
  R-->>C: Forward envelope
  C->>C: Unwrap key and authenticate/decrypt
```

## CI

GitHub Actions verifies the project on Node.js 20 for pushes to the main, feature, and fix branches, and for pull requests targeting main. The workflow runs `npm ci`, lint, tests, and build verification.

## Product facts and references

Apple's public materials describe Bluetooth for finding, Ultra Wideband for Precision Finding on supported devices, and NFC for Lost Mode interactions. Apple's tag does not include GPS, Wi-Fi, or cellular connectivity in its published specifications. Nearby Apple devices provide the network observation and connectivity path.

- [Apple AirTag](https://www.apple.com/airtag/)
- [Apple Platform Security: Find My security](https://support.apple.com/guide/security/find-my-security-sec6cbc80fd0/web)
- [Apple Find My network accessory program](https://developer.apple.com/find-my/)
- [AirTag technical specifications](https://support.apple.com/en-us/111847)
- [Unwanted tracking alerts](https://support.apple.com/HT212227)

For generation-specific AirTag 2 claims, use Apple's [2026 announcement](https://www.apple.com/newsroom/2026/01/apple-introduces-new-airtag-with-expanded-range-and-improved-findability/) and current support specifications. Do not turn “up to 50% farther” into a universal metre range.

## Security and ethical use

This demo is not a tracking service and is not production-ready. Do not use it to track people or property without informed consent. See [SECURITY.md](SECURITY.md) and [docs/security-and-privacy.md](docs/security-and-privacy.md).

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under MIT; see [LICENSE](LICENSE).
