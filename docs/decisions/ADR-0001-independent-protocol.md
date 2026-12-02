# ADR-0001: Implement an independent lab protocol

- Status: Accepted
- Date: 2026-12-03

## Context

The first repository version was a single-process cryptography demonstration. It did not implement a functioning observer-to-relay-to-owner path. Connecting to Apple's Find My network would require proprietary/certification boundaries and is not an appropriate assumption for an independent learning project.

## Decision

Implement a small, independent system with a custom BLE identifier, synthetic observer, optional ESP32 beacon and Bleak gateway, Flask API, SQLite persistence, per-report hybrid encryption, and browser-side owner decryption.

## Consequences

- The project can be run and tested without Apple accounts, private Apple APIs, or Apple hardware.
- The cryptographic and BLE choices are explicit teaching examples, not Apple's protocol.
- The system is not compatible with Find My and must not be represented as an AirTag clone.
- Security and production gaps remain documented rather than implied to be solved.
