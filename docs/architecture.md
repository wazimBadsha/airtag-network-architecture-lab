# Architecture and component boundaries

## Purpose

Beacon Lab is a runnable, independent model of a privacy-aware Bluetooth observation system. It implements an observer-to-owner encrypted reporting pipeline. It is inspired by general systems concepts visible in crowdsourced item finding, but it is not an AirTag or Find My implementation.

## Components

1. Beacon: optional ESP32 firmware broadcasts an eight-byte HMAC-derived ephemeral identifier in a custom BLE service-data field. It does not know its location.
2. Observer gateway: the synthetic CLI or optional Bleak scanner detects a beacon identifier and supplies an observer location. The BLE gateway's location is configured for the lab; this release does not read GPS.
3. Owner enrollment: the owner browser creates an RSA-3072 key pair. Only the DER-encoded public key is registered with the API. The private key is exported by the browser and kept by the owner.
4. Report producer: the observer fetches the registered public key, creates a location payload, encrypts it with a fresh AES-256-GCM content key, and wraps that content key using RSA-OAEP with SHA-256.
5. API relay: a Flask API authenticates the observer, validates outer metadata and envelope structure, and stores the envelope in SQLite. It does not decrypt the location payload.
6. Owner client: the browser fetches ciphertext and decrypts it locally with the imported private key. It validates that the decrypted device ID, observation timestamp, and accuracy agree with the outer report metadata before plotting the location.
7. Storage: SQLite stores a device's public key plus report metadata and opaque encrypted envelopes. A named Docker volume persists the database across container restarts.

## End-to-end sequence

    Owner browser       Flask API       ESP32 / synthetic       Observer gateway      SQLite
         |                  |             beacon/observer              |                |
         |-- public key --->|                                           |                |
         |                  |-- store key ---------------------------->|                |
         |                  |<-- fetch public key ----------------------|                |
         |                  |                                           |                |
         |                  |<-- encrypted envelope + metadata --------|                |
         |                  |-- persist ciphertext ------------------------------------->|
         |<-- encrypted report list -----------------------------------|                |
         |-- local decrypt --> map + history                                          |

## Trust boundaries

- The owner browser creates and holds the private key. The API must never receive it.
- The observer gateway sees the observer coordinates and the device it reports for. It is a trusted participant in this lab; the API cannot verify that its location is truthful.
- The API/database see device identifiers, timestamps, accuracy values, report sizes, and transport metadata, but not the encrypted coordinates inside the payload.
- The BLE radio channel is observable and can be jammed, replayed, or relayed. The lab's rotating identifier only reduces static identifier exposure; it is not distance bounding or a complete anti-tracking protocol.

## Deliberate simplifications

- One owner/deployment, represented by two long random shared bearer tokens.
- SQLite rather than a managed database.
- No user accounts, per-observer identities, enrollment approval workflow, or device revocation.
- The synthetic CLI and BLE gateway use configured coordinates instead of a mobile location provider.
- The dashboard uses a browser-exported private key file; it is not protected by a password or OS secure enclave.
- No signed observations, anti-relay mechanism, rate limiting, retention scheduler, or distributed deployment.
- Leaflet and OpenStreetMap tiles are loaded from external services; the application itself remains local.

## Scaling path

For a real multi-tenant product, replace shared tokens with principal-scoped authentication, move to a relational database with migrations, add observer identities and attestation, bind all report metadata cryptographically, use managed key storage and device revocation, add replay/rate controls, define retention and abuse workflows, and deploy behind TLS with observability. Review cryptographic and radio protocols independently before hardware production.
