# Verification and test plan

## Automated checks

Run locally:

    pip install -r requirements-dev.txt
    python -m compileall -q app.py observer tests
    pytest
    node --check web/app.js

GitHub Actions installs pinned dependencies, compiles the Python modules, runs the API/encryption tests plus a real loopback HTTP integration test using the repository's observer client, checks dashboard JavaScript syntax, builds the runtime Docker image, starts the container with temporary credentials and a named data volume, and smoke-tests the health endpoint, dashboard route, and writable database directory.

## Covered behavior

- Owner key enrollment and public-key retrieval by the observer.
- Observer posts an encrypted location report.
- API response contains the encrypted envelope but no plaintext coordinates.
- Owner private-key decryption recovers the location payload.
- Owner/observer API-token separation.
- Rejection of observations older than the freshness window.
- Duplicate report UUID rejection.
- Invalid observer coordinates, accuracy values, public keys, and unknown devices.
- A real HTTP observer-to-owner flow using synthetic coordinates and the repository's observer client.
- Encrypted envelope confidentiality at both the HTTP response and SQLite storage layers.
- SQLite report persistence after recreating the Flask application.
- Health endpoint and dashboard route startup.
- Container process can write to the mounted data directory.

## Manual end-to-end acceptance

1. Start the API using Docker Compose.
2. Register a new device in the browser and save its downloaded private key file.
3. Submit two or more synthetic observations with different coordinates.
4. Confirm reports appear after refreshing the dashboard.
5. Confirm the map markers and table locations appear only after owner decryption.
6. Inspect GET /api/devices/{id}/reports with the owner token and verify the response contains ciphertext but no coordinate fields.
7. Restart the API container and confirm reports persist in the named SQLite volume.
8. Import the downloaded owner key into a fresh browser session and confirm earlier reports decrypt.

## Not covered by CI

- Actual ESP32 compilation, firmware flashing, radio range, antenna performance, clock drift, or battery life.
- Physical GPS receiver integration.
- Multi-user authorization, penetration testing, external TLS configuration, abuse monitoring, and production load.
- Browser compatibility across every browser/version or availability of third-party map tiles/CDN services.

A passing CI run is evidence for the automated checks above only; it is not a production-readiness or security certification.
