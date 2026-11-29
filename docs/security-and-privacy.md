# Security and privacy

## Threat model covered by tests

- An honest-but-curious relay can inspect the report object.
- An in-transit attacker modifies ciphertext.
- An attacker does not possess the owner's private key.
- Invalid coordinate, timestamp, accuracy, token-secret, and envelope inputs are supplied.

## Demonstrated controls

- Fresh random content key per report.
- AES-256-GCM authenticated encryption.
- RSA-OAEP with SHA-256 key wrapping.
- HMAC-SHA-256 pseudonymous time-window token.
- Input validation and tamper/wrong-key tests.

## Risks not solved

Metadata correlation (timestamps, packet size, IP addresses and access patterns), compromised keys, malicious observers, false location reports, replay and ordering, denial of service, account takeover, secure key storage, device attestation, key revocation, abuse response, and unwanted-tracker safety.

A production design requires independent protocol and cryptographic review, formal key lifecycle, authenticated enrollment, replay resistance, privacy-preserving telemetry, rate limits, retention controls, abuse monitoring, penetration testing, and legal/privacy review.

Do not use this demo to track people or property without informed consent. Do not deploy it as a tracking service.
