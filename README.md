# AirTag Network Architecture Lab

A developer-focused, **educational simulation** of a crowdsourced Bluetooth finding network. The project explains how low-power discovery, nearby observer devices, encrypted location reports, relay services, and owner-side decryption can fit together in a privacy-conscious distributed system.

> **Important scope boundary:** This repository is not an AirTag implementation. It does not scan for real AirTags, access device location, connect to Apple's Find My network, or reproduce Apple's proprietary protocols or cryptographic design. All devices, identifiers, keys, and coordinates in the lab are synthetic.

## Learning objectives

- Understand the separation between a Bluetooth beacon, an observer device, a relay, and an owner client.
- Explore authenticated encryption and public-key key wrapping in a controlled demo.
- See why encryption does not automatically eliminate metadata leakage.
- Test integrity failures, malformed input, key rotation boundaries, and stale observations.
- Distinguish public product facts from illustrative implementation choices.

## Repository status

The repository is being initialized as an educational engineering lab. See [docs/](docs/) for architecture, security assumptions, protocol boundaries, and verification guidance.

## Requirements

- Node.js 20 or newer
- npm (lockfile will be committed with the runnable sample)

## Quick start

The runnable demo and tests will be documented here once the implementation is committed.

## Product facts vs. simulation

Apple's public documentation describes AirTag as using Bluetooth for finding, Ultra Wideband for Precision Finding on supported devices, and NFC for Lost Mode interactions. The AirTag itself does not provide GPS, Wi-Fi, or cellular connectivity. The Find My network's detailed accessory protocol is not fully specified by this educational project.

This lab's AES-GCM / RSA-OAEP example is a generic cryptographic teaching pattern, **not a claim about Apple's exact protocol**.

## Primary references

- [Apple AirTag](https://www.apple.com/airtag/)
- [Apple Platform Security: Find My security](https://support.apple.com/guide/security/find-my-security-sec6cbc80fd0/web)
- [Apple Find My network accessory program](https://developer.apple.com/find-my/)
- [Apple Support: unwanted tracking alerts](https://support.apple.com/HT212227)

## License

MIT. See [LICENSE](LICENSE).
