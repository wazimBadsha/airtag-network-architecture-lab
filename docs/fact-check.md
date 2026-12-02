# Product facts and source boundaries

This project discusses Apple's AirTag as a real-world system and implements a separate educational architecture. Keep those statements distinct.

| Topic | Evidence-based description | Source |
|---|---|---|
| Original AirTag radios | Apple's published specifications list Bluetooth, U1 Ultra Wideband, and NFC tap for Lost Mode. The page does not list GPS, Wi-Fi, or cellular on the tag. | https://support.apple.com/en-us/111847 |
| AirTag (2nd generation) | Apple's 2026 specs list Bluetooth, second-generation UWB, and NFC tap for Lost Mode. | https://support.apple.com/en-in/126203 |
| Find My offline finding | Apple Platform Security explains nearby Apple devices detecting Bluetooth signals and relaying approximate location, with end-to-end encryption and anonymity protections. | https://support.apple.com/guide/security/find-my-security-sec6cbc80fd0/web |
| Public-key rotation | The same Platform Security page says offline finding devices replace their public key approximately every 15 minutes. It is not safe to generalize that schedule to every AirTag implementation detail without AirTag-specific protocol evidence. | https://support.apple.com/guide/security/find-my-security-sec6cbc80fd0/web |
| AirTag (2nd generation) launch | Apple announced the second-generation AirTag on 26 January 2026. | https://www.apple.com/in/newsroom/2026/01/apple-introduces-new-airtag-with-expanded-range-and-improved-findability/ |
| Precision Finding range | Apple says up to 50% farther than the previous generation; do not convert this into a universal metre radius. | 2026 Apple announcement and tech specs |
| Watch Precision Finding | Requires AirTag (2nd generation), Apple Watch Series 9 or later / Ultra 2 or later, and watchOS 26.2.1 or later. | https://support.apple.com/en-in/120373 |
| Share Item Location | Apple announced the feature on 11 November 2024. The 2026 announcement says more than 50 airlines accept the links. | https://www.apple.com/newsroom/2024/11/apples-find-my-enables-sharing-location-of-lost-items-with-third-parties/ |
| Beacon Lab identifier | Eight-byte HMAC-derived EID with a five-minute slot; this is a lab protocol, not Apple's identifier design. | docs/protocol.md |
| Beacon Lab encryption | RSA-OAEP-256 + AES-256-GCM; a generic educational choice, not Apple's deployed Find My cryptographic suite. | docs/protocol.md |

## Primary sources

- Apple — AirTag (2nd generation) announcement, 26 January 2026: https://www.apple.com/in/newsroom/2026/01/apple-introduces-new-airtag-with-expanded-range-and-improved-findability/
- Apple Support — AirTag (2nd generation) technical specifications: https://support.apple.com/en-in/126203
- Apple Support — original AirTag technical specifications: https://support.apple.com/en-us/111847
- Apple Platform Security — Find My security: https://support.apple.com/guide/security/find-my-security-sec6cbc80fd0/web
- Apple Support — Apple Watch Precision Finding requirements: https://support.apple.com/en-in/120373
- Apple — Share Item Location, 11 November 2024: https://www.apple.com/newsroom/2024/11/apples-find-my-enables-sharing-location-of-lost-items-with-third-parties/

## Secondary implementation references

- OpenHaystack research project: https://github.com/seemoo-lab/OpenHaystack
- FindMy.py community implementation: https://github.com/malmeloo/FindMy.py
- fonek independent prototype: https://github.com/lodjim/fonek

These projects are independent research/prototype references and are not Apple endorsements. Do not copy their code or assume current security status without reviewing their licenses, commits, and documentation.
