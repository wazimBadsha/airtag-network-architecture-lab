# Architecture

## Scope

This is a generic educational model, not an AirTag implementation. It does not scan Bluetooth, read device location, connect to Find My, or reproduce Apple's proprietary accessory protocol.

## Components

1. **Beacon (conceptual):** emits a short-range identifier. BLE advertising is not implemented.
2. **Observer (synthetic):** detects a beacon and estimates its own location. The demo receives synthetic coordinates.
3. **Report producer:** encrypts an observation for the owner.
4. **Relay (conceptual):** forwards an opaque envelope. No network service or persistence is implemented.
5. **Owner client:** unwraps the content key and authenticates/decrypts the report.

## Sequence

```mermaid
sequenceDiagram
  participant B as Beacon (conceptual)
  participant O as Observer (synthetic)
  participant R as Relay (conceptual)
  participant C as Owner client
  B->>O: BLE advertisement (not implemented)
  O->>O: Estimate observer location (synthetic input)
  O->>O: Encrypt report for owner
  O->>R: Opaque encrypted envelope
  R-->>C: Forward opaque envelope
  C->>C: Unwrap key and authenticate/decrypt
```

## Cryptographic teaching pattern

Each report gets a fresh 256-bit content key and 96-bit nonce. AES-256-GCM encrypts and authenticates the payload. RSA-OAEP with SHA-256 wraps the content key for the owner's public key. This is a generic demonstration choice, not a statement about Apple's deployed algorithms.

The HMAC-derived lookup token has a configurable time window. The 15-minute default is a simulator setting, not an AirTag identifier-rotation claim.

## Production gaps

No persistence, API, account system, device enrollment, key lifecycle, key revocation, replay protection, rate limiting, observability, Bluetooth stack, location provider, or operational deployment is included.
