# AirTag Network Architecture Lab

Beacon Lab is a runnable, independent reference implementation for learning how a privacy-aware Bluetooth finding system can be assembled: BLE beacon identifiers, observer gateways, encrypted reports, an API relay, persistent storage, and owner-side decryption.

> Not Apple Find My: This project does not scan for or locate AirTags, connect to Apple's Find My network, use Apple's private APIs, or reproduce Apple's proprietary protocol. It is an independent lab with its own BLE advertisement format, key management, API, and cryptographic envelope. Use it only with devices and locations you own or have permission to test.

## What is implemented

- Owner enrollment: the browser creates an RSA-3072 key pair and sends only the public key to the API. The private key is downloaded as an owner key file and stays client-side.
- Observer ingestion API: separate owner and observer bearer credentials, request-size limits, input validation, duplicate-report rejection, and timestamp freshness checks.
- End-to-end report encryption: the observer encrypts each location payload with a fresh AES-256-GCM key and wraps that key with the owner's RSA-OAEP-256 public key.
- Persistent relay: Flask + SQLite stores report metadata and the encrypted envelope. The API never receives plaintext coordinates.
- Owner dashboard: imports the owner's private key in the browser, decrypts reports locally, displays a map, and shows observed/received timestamps and accuracy.
- Synthetic observer: a Python CLI submits an observation with test coordinates.
- Optional hardware path: ESP32 firmware broadcasts a rotating, lab-specific HMAC identifier; a Python BLE gateway scans it and submits an encrypted observation.
- Verification: pytest integration tests, Python compilation checks, dashboard JavaScript syntax validation, Docker image build and runtime smoke test in GitHub Actions.

## Architecture

    ESP32 beacon / synthetic observer
             |
             | lab BLE identifier / synthetic coordinate input
             v
    Observer gateway ---- fetch owner public key ----> Flask API
             |                                      |
             | encrypted report                     v
             +--------------------------------> SQLite
                                                    |
                                      encrypted reports only
                                                    v
                                       Owner browser decrypts
                                                    |
                                           Map + history

The BLE firmware is optional. The default local path uses the synthetic observer, so the entire application can be exercised without an ESP32 or GPS receiver.

## Quick start

Requirements: Docker Engine and Docker Compose.

1. Clone the repository and create two independent secrets:

       cp .env.example .env
       openssl rand -hex 32
       openssl rand -hex 32

2. Put the first generated value in OWNER_API_TOKEN and the second in OBSERVER_API_TOKEN in .env. Do not keep the example placeholders and do not commit .env.

3. Start the API and dashboard:

       docker compose up --build -d
       docker compose logs -f api

4. Open http://localhost:8000, paste the owner token, and connect.

5. Enroll a beacon. The browser generates its key pair, registers the public key, and downloads a JSON owner key file. Store that file securely. The API cannot recover the private key.

6. Install the observer dependencies on the host and submit a synthetic observation:

       python3 -m venv .venv
       source .venv/bin/activate
       pip install -r requirements-dev.txt

       export OBSERVER_API_TOKEN='<the value from .env>'
       python -m observer.simulate \
         --device-id '<device UUID from the dashboard>' \
         --latitude 12.9716 \
         --longitude 77.5946 \
         --accuracy 18

7. Return to the dashboard, select the beacon, and click Load latest reports. The browser decrypts the report and plots the observation.

The example coordinates are synthetic. They are not fetched from the machine running the simulator.

## Optional ESP32 BLE path

The ESP32 advertises an eight-byte HMAC-derived ephemeral identifier in this project's custom service data. The gateway recognises current/previous five-minute identifiers using a shared per-beacon secret in its local configuration.

1. Read hardware/esp32/README.md.
2. Generate a 32-byte secret with openssl rand -hex 32.
3. Put the same secret in the firmware and in a local observer/devices.json copied from observer/devices.example.json. Put the enrolled device UUID in that file.
4. Flash hardware/esp32/rotating_beacon.ino.
5. Install the optional scanner dependency:

       pip install -r requirements-ble.txt

6. Configure the gateway's lab observer position and token:

       export OBSERVER_API_TOKEN='<the value from .env>'
       export OBSERVER_LATITUDE=12.9716
       export OBSERVER_LONGITUDE=77.5946
       export OBSERVER_ACCURACY_METERS=50
       python -m observer.ble_gateway

The configured gateway coordinates are a deliberate stand-in for a location provider. The scanner does not access GPS in this release. The beacon itself has no location sensor.

## Local verification

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-dev.txt
    python -m compileall -q app.py observer tests
    pytest
    node --check web/app.js

GitHub Actions runs the Python tests, browser syntax check, Docker image build, and container runtime smoke test on pull requests and pushes to main, feat/**, and fix/**. It also verifies the container can write to its mounted data directory. Hardware flashing/radio behavior is a manual validation step.

## API overview

All endpoints except / and /healthz require a bearer token.

| Method | Endpoint | Credential | Purpose |
|---|---|---|---|
| GET | /healthz | None | Health probe |
| GET | /api/devices | Owner | List enrolled devices |
| POST | /api/devices | Owner | Register a device public key |
| GET | /api/devices/{id}/public-key | Observer | Retrieve the device public key |
| POST | /api/devices/{id}/reports | Observer | Store an encrypted report |
| GET | /api/devices/{id}/reports | Owner | Retrieve encrypted reports |

See docs/api.md and docs/protocol.md for request shapes and the envelope format.

## Security and operational boundaries

This is a local-first reference implementation, not a production tracking service. It currently uses two shared static bearer tokens for a single-owner deployment, SQLite, and a locally trusted observer gateway. It does not provide user accounts, per-gateway identities, hardware attestation, TLS termination, key revocation, signed observations, or production-grade replay protection. Duplicate report UUIDs are rejected and old/future timestamps are bounded, but a compromised observer can still submit fabricated observations.

The API can see device IDs, observation timestamps, accuracy, ciphertext size, and transport metadata. Coordinates and other payload fields are encrypted for the owner. The observer necessarily sees the coordinates it is submitting. The browser's downloaded PKCS#8 private-key file is not password-encrypted; protect it accordingly.

Do not expose the API directly to the public internet. Use a TLS-terminating reverse proxy, secure secret management, authentication and authorization per principal, key lifecycle management, rate limiting, retention controls, monitoring, and independent security review before any real deployment. See docs/security-and-privacy.md.

## Repository map

- app.py — Flask API, auth boundaries, SQLite persistence, validation.
- observer/crypto.py — hybrid report encryption.
- observer/client.py — observer API client and coordinate validation.
- observer/simulate.py — synthetic observation CLI.
- observer/ble_gateway.py — optional Bleak-based ESP32 observer.
- web/ — owner dashboard and browser-side decryption.
- hardware/esp32/ — lab beacon sketch and hardware instructions.
- tests/ — API, crypto-envelope, auth, persistence, and validation tests.
- docs/ — architecture, protocol, security, API, verification, and source notes.
- article/medium-draft.md — updated Medium article draft.

## References

- Apple AirTag: https://www.apple.com/airtag/
- Apple Platform Security — Find My security: https://support.apple.com/guide/security/find-my-security-sec6cbc80fd0/web
- Apple AirTag (2nd generation) technical specifications: https://support.apple.com/en-in/126203
- Apple Find My network accessory program: https://developer.apple.com/find-my/
- OpenHaystack research implementation: https://github.com/seemoo-lab/OpenHaystack
- FindMy.py research tooling: https://github.com/malmeloo/FindMy.py
- fonek independent prototype: https://github.com/lodjim/fonek

See docs/fact-check.md for the boundary between Apple's published facts and this lab's independent engineering choices.
