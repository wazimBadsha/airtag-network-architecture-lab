# Lab protocol and cryptographic envelope

This document specifies Beacon Lab's own demonstration protocol. It is not Apple's Find My protocol and should not be used to infer how AirTag accessories work.

## 1. BLE identifier format

The optional ESP32 beacon advertises service data under the lab UUID:

    12345678-1234-5678-1234-56789abcdef0

The service-data value is eight bytes:

    EID = Truncate64(HMAC-SHA-256(secret, "airtag-lab:beacon:v1:" || decimal(utc_slot)))

- secret is a random 32-byte value provisioned to the ESP32 and the matching local observer configuration.
- utc_slot = floor(unix_time_seconds / 300).
- The beacon rotates every five minutes after synchronizing UTC time.
- The gateway accepts the current and immediately previous slot to tolerate clock boundaries.
- The service UUID, HMAC domain string, slot size, truncation, and payload are lab choices.

A shared secret on an ordinary ESP32 is extractable by a sufficiently capable physical attacker. The design does not provide secure element storage, challenge-response, distance bounding, or protection from a malicious observer.

## 2. Owner key enrollment

The browser creates an RSA-3072 key pair with exponent 65537 and SHA-256 OAEP support using Web Crypto. It exports the public key as DER SubjectPublicKeyInfo and POSTs the base64url representation to the owner-authenticated enrollment endpoint.

The private key is exported as PKCS#8 in a JSON file downloaded to the owner. The API never receives or stores the private key. The key file is plaintext and must be kept private. A lost private key means existing encrypted reports cannot be decrypted.

## 3. Report envelope

For each observation the gateway:

1. Generates a fresh random 256-bit content-encryption key.
2. Generates a fresh 96-bit GCM nonce.
3. Serializes the payload as UTF-8 JSON.
4. Encrypts the payload using AES-256-GCM (128-bit authentication tag).
5. Wraps the content key with the owner's RSA public key using OAEP / SHA-256.
6. Sends the encrypted envelope and limited outer metadata to the API.

Envelope JSON shape:

    {
      "version": 1,
      "algorithm": "RSA-OAEP-256+A256GCM",
      "nonce": "base64url-12-byte-nonce",
      "ciphertext": "base64url-ciphertext-and-16-byte-GCM-tag",
      "wrappedKey": "base64url-3072-bit-RSA-ciphertext"
    }

The encrypted payload includes device ID, coordinates, observation timestamp, accuracy, and observation source. The owner browser decrypts with the private key. It checks that the payload's device ID, timestamp, and accuracy match the outer metadata before using the coordinates.

## 4. Visible metadata

The relay stores and returns the device UUID, report UUID, observed timestamp, server receive timestamp, accuracy estimate, ciphertext length, and envelope. Network infrastructure may also observe IP addresses, request timing, and traffic patterns. The coordinates and observation source are inside the encrypted payload.

## 5. Algorithms are teaching choices

AES-256-GCM, RSA-OAEP-256, a five-minute HMAC identifier window, and the custom BLE payload are generic choices for this independent sample. They do not describe Apple's deployed cryptographic suite, key rotation cadence, Bluetooth payload, or accessory specification.
