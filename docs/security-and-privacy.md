# Security and privacy review

## Assets

- Owner private key and downloaded key file.
- Device public-key registry and device identifiers.
- Location coordinates and observation source inside encrypted report payloads.
- Observer/API credentials.
- BLE shared secrets provisioned to tags and gateway configuration.
- Report metadata and SQLite database.

## Threats considered

- Curious or compromised relay operator reading report contents.
- Network attacker modifying a report in transit.
- Unauthorized clients attempting owner/observer API operations.
- Duplicate report submissions and stale/future timestamps.
- Malformed JSON, public keys, report envelopes, and coordinate inputs.
- Casual BLE observers correlating a beacon by a persistent identifier.

## Controls implemented

- Owner private key is generated in the browser and is not sent to the API.
- Observer encrypts report payloads before API submission.
- Per-report random AES-256-GCM key and nonce; GCM authentication rejects ciphertext modification.
- RSA-OAEP with SHA-256 wraps the content key for the owner.
- Separate owner and observer bearer credentials; minimum 32-character distinct configured secrets; constant-time token comparison.
- Public key type/size/exponent validation.
- Request body size limit, field validation, report age/future-skew checks, and duplicate report UUID rejection.
- SQLite parameterized queries, foreign keys, and database persistence.
- Basic security response headers and no-store for dashboard/API responses.

## Data visible to the relay

The API can see the device UUID, report UUID, observed timestamp, receive timestamp, accuracy metadata, encrypted envelope and its approximate size. Reverse proxies and hosting providers may additionally see source IP, request timing, and network metadata. It cannot read the payload coordinates without the owner private key.

The observer gateway sees the coordinates it submits and knows which device it is reporting. It is a trusted component in this lab. The system does not attest observer devices or independently prove the observer's position.

## Important gaps (not production-ready)

- Shared static owner/observer tokens are not user accounts, per-device authorization, or per-gateway identity.
- The browser exports a plaintext PKCS#8 private key file. The user must store it securely; the app does not encrypt it with a passphrase or use an OS key store.
- No key rotation, revocation, recovery, device deletion, or multi-owner access policy.
- No signature or device attestation for reports; an observer with the shared credential can fabricate coordinates and accuracy values.
- Duplicate UUID rejection is idempotency, not complete replay protection. A malicious observer can create a new UUID for an old or false observation within the permitted time window.
- No rate limiting, quotas, retention/deletion scheduler, audit trail, anomaly detection, or abuse response.
- The BLE shared secret is stored in ESP32 firmware and local gateway configuration; physical extraction is possible.
- EID rotation does not stop real-time relay attacks, radio jamming, direction finding, or all correlation.
- No GPS integration, location-provider validation, secure boot, firmware signing workflow, or battery/power qualification.
- TLS is not configured in the container. Keep the default deployment on localhost or add a TLS-terminating reverse proxy before remote use.
- No penetration test, independent cryptographic review, or hardware verification has been performed.

## Safe use

Use only synthetic observations or hardware and assets you own or are explicitly authorized to test. Do not track people, vehicles, or property without informed consent. Do not deploy the service as a public tracking API. The design is an educational prototype and is not a safety or security guarantee.
