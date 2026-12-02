# Contributing

Thanks for improving Beacon Lab.

## Non-negotiable scope

- Keep the distinction between Apple's published Find My behavior and this project's independent lab protocol explicit.
- Do not add Apple private API access or describe the project as an AirTag/Find My implementation.
- Use synthetic locations in tests and examples. Do not commit real location histories, owner private keys, BLE secrets, or API credentials.
- Do not present the prototype as production-ready or security-certified.

## Development

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-dev.txt
    python -m compileall -q app.py observer tests
    pytest
    node --check web/app.js

Optional BLE dependencies:

    pip install -r requirements-ble.txt

## Pull requests

Include the motivation, data-flow changes, trust-boundary implications, threat-model updates, test evidence, and documentation changes. Add tests for both success and failure paths. Update docs/protocol.md for changes to the BLE or encrypted-report format and docs/fact-check.md for any new Apple product claims.
