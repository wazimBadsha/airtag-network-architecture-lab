# HTTP API

Base URL for local development: http://localhost:8000

All API routes use JSON. Send credentials as Authorization: Bearer <token>. The owner token and observer token are separate, randomly generated values.

## Health

GET /healthz — no authentication. Returns {"status":"ok"}.

## List devices

GET /api/devices — owner token.

Response contains a devices array with each enrolled device's UUID, name, and creation timestamp.

## Enroll a device

POST /api/devices — owner token.

Request JSON fields:
- name: display name, 1–80 characters.
- publicKey: base64url-encoded DER SubjectPublicKeyInfo RSA public key, minimum 3072 bits, exponent 65537.

Response: HTTP 201 with id, name, and createdAt.

## Fetch the owner's public key

GET /api/devices/{deviceId}/public-key — observer token. Returns the public key in the same base64url DER form. Public keys are not confidential.

## Submit an encrypted observation

POST /api/devices/{deviceId}/reports — observer token.

Request JSON fields:
- reportId: UUID used for duplicate submission detection.
- observedAt: ISO-8601 timestamp with timezone.
- accuracyMeters: visible accuracy estimate between 0 and 100000.
- envelope: version 1, algorithm RSA-OAEP-256+A256GCM, base64url nonce, ciphertext-plus-tag, and wrappedKey.

The API validates the envelope structure and visible metadata, but does not decrypt or validate the encrypted coordinates. The owner browser validates payload fields after decryption. Report timestamps older than the configured age limit (default 24 hours), timestamps more than five minutes in the future, and duplicate report UUIDs are rejected.

## Retrieve reports

GET /api/devices/{deviceId}/reports?limit=100 — owner token. Limit must be from 1 to 500. Returns visible report metadata plus the opaque envelope. Coordinates remain encrypted in the API response.

## Error responses

Errors are JSON objects with an error message. Common statuses: 400 invalid input, 401 missing/invalid credential, 404 unknown device, 409 duplicate report UUID, and 413 request body too large.
