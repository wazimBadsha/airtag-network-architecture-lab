# An AirTag Has No GPS. Build the Distributed-System Pieces Behind It

*How Bluetooth discovery, crowdsourced observation, encrypted reports, and owner-side decryption fit together — with a runnable developer lab that does not pretend to implement Apple's Find My network.*

**By Badhusha K · Senior Software Engineer**  
**Updated: 3 December 2026**

Imagine leaving a suitcase at an airport. Later, from another city, you open Find My and see where the suitcase was last detected.

The surprising part is that the AirTag inside the suitcase does not contain a GPS receiver, Wi-Fi radio, or cellular modem. Apple's published specifications list Bluetooth, Ultra Wideband, and NFC capabilities, not those connectivity systems on the tag itself.

The interesting technology is not a miniature satellite tracker. It is a distributed system: a low-power radio endpoint, nearby participating devices, an internet relay path, and privacy protections around location reporting.

For engineers, AirTag is a useful case study in edge computing, opportunistic connectivity, crowdsourced sensing, cryptographic boundaries, and privacy-by-design.

This article first explains the system Apple documents. Then it introduces a separate, open developer lab that implements a small end-to-end version of the underlying architectural ideas.

## 1. The tag does not calculate its own global location

Apple's AirTag specifications list Bluetooth for proximity finding, Ultra Wideband for Precision Finding on supported devices, and NFC tap for Lost Mode. They do not list GPS, Wi-Fi, or cellular connectivity on the tag itself.

At a high level, an AirTag emits a Bluetooth signal. A participating Apple device that comes within range can detect it. That nearby device already has location services and an internet connection, so it can contribute an approximate location observation to the Find My network. The owner can later retrieve the available report through Find My.

The distinction is important:

**The AirTag does not need to know its global coordinates. A nearby device contributes the location context.**

It is also too simplistic to say that the finder always uses GPS. A phone's location estimate can combine satellite positioning with Wi-Fi, cellular observations, motion sensors, and other inputs depending on the environment.

Apple describes this as a crowdsourced network: nearby participating Apple devices can detect Bluetooth signals and relay approximate location information to the owner.

## 2. Think of it as a distributed observation pipeline

A simplified conceptual flow looks like this:

    AirTag
      |
      | Bluetooth advertisement
      v
    Nearby participating Apple device
      | detects the signal
      | estimates its own location
      | contributes a protected observation
      v
    Find My network services
      | relay the report
      v
    Owner's Apple device
      |
      v
    Find My app

This is an architectural view, not a protocol trace. Apple's Find My accessory protocol and deployed implementation details should not be inferred from this diagram.

### The beacon: advertise, don't upload

The tag broadcasts a low-power Bluetooth signal. It does not independently send coordinates to a cloud API. That is a useful hardware design choice for a small battery-powered accessory.

Apple documents frequently changing Bluetooth identifiers as part of its protections against unwanted tracking. The exact details should be taken from the relevant technical specification rather than guessed from a simplified diagram.

### The observer: become a temporary bridge

A nearby participating device detects the signal, estimates its own location, and relays an observation using its internet connection.

This is a powerful distributed-systems decision: a constrained endpoint can reuse infrastructure that is already present in the environment. Airports, railway stations, shopping centres, and city streets may provide many potential observers.

But coverage is opportunistic, not guaranteed. Fewer participating devices mean fewer opportunities for a recent observation.

### The relay: move data without needing its plaintext

Apple's Platform Security documentation describes Find My as using public-key cryptography and end-to-end encrypted location reporting. Apple says it does not learn the identity of the finder or the owner from the report contents and headers.

The general engineering principle is:

**Separate routing from plaintext access.** A service may need to move sensitive data without needing permission to read it.

Encryption does not eliminate every metadata risk. Timing, packet size, access patterns, and network-level information still deserve consideration.

### The owner: display the newest available observation

The owner sees a location report available to the network. It is not necessarily a continuous live stream. If no participating device detects the tag, the visible location may become stale.

A well-designed tracking product should make freshness visible. “Last seen at 10:42” communicates something very different from a map pin that appears current but is actually old.

## 3. Bluetooth, Ultra Wideband, and NFC have different jobs

These technologies solve different problems.

| Technology | Role | Developer mental model |
|---|---|---|
| Bluetooth Low Energy | Discovery and proximity finding | Low-power beacon |
| Finder device location services | Estimate where the observer is | External location context |
| Finder device internet connection | Relay an observation | Opportunistic store-and-forward |
| Ultra Wideband | Help a compatible nearby device estimate direction and distance | Short-range spatial interaction |
| NFC | Let a person who finds an item interact with Lost Mode information | Deliberate hand-off |

Bluetooth helps discover the item. UWB helps answer “where is it relative to me?” on supported hardware. NFC supports a deliberate interaction when someone physically finds the item.

These are complementary capabilities, not interchangeable radios.

## 4. What changed with AirTag (2nd generation)?

Apple announced AirTag (2nd generation) on **26 January 2026**.

The announcement describes Apple's second-generation Ultra Wideband chip, an upgraded Bluetooth chip, Precision Finding from up to 50% farther away than the previous generation, and a speaker that is 50% louder. Apple says the louder speaker can be heard from up to twice the distance.

Be precise with range claims. “Up to 50% farther” is not a universal 60-metre Bluetooth radius. It is Apple's comparative Precision Finding claim, and real-world performance depends on device compatibility, orientation, obstructions, interference, and environment.

The second-generation model also supports Precision Finding from compatible Apple Watch models: Apple Watch Series 9 or later and Apple Watch Ultra 2 or later with watchOS 26.2.1 or later. The original AirTag does not support that watch-based Precision Finding feature.

Apple's 2026 technical specifications list 85% recycled plastic in the enclosure, 100% recycled rare earth elements in the magnets, and 100% recycled gold plating and tin solder in Apple-designed printed circuit boards.

One more distinction matters for luggage workflows: Share Item Location did not originate with AirTag 2. Apple announced the Find My sharing feature on **11 November 2024**. In its January 2026 announcement, Apple said more than 50 airlines had partnered to accept Share Item Location links.

## 5. Privacy is part of the architecture

A crowdsourced tracker has an inherent tension: many nearby devices help find lost property, but the system must not become an easy surveillance network.

Apple documents protections such as changing Bluetooth identifiers, end-to-end encrypted reporting, and unwanted-tracker alerts. It also provides cross-platform unwanted-tracking support developed with Google.

A useful nuance about identifier timing: Apple's Platform Security guide, published on 18 February 2021, describes approximately 15-minute public-key rotation for its offline-finding design. That explanation discusses offline-finding devices and a P-224 public-key construction. It should not be casually repackaged as a universal AirTag accessory broadcast schedule. A product-specific claim needs product-specific evidence.

The broader engineering lesson is that safety needs layers: reduce identifier correlation, constrain access to location, detect suspicious co-travel, provide audible and operating-system warnings, make disabling straightforward, and test misuse scenarios.

No single protection should be described as eliminating every misuse case. AirTags are designed for belongings, not for tracking people or property without consent.

## 6. Build the architecture yourself: Beacon Lab

A conceptual diagram is useful, but developers learn more when they can run the entire flow and inspect its trust boundaries.

I rebuilt the companion repository as **Beacon Lab**, an independent, runnable system that demonstrates an observer-to-owner encrypted reporting path.

Repository: https://github.com/wazimBadSha/airtag-network-architecture-lab

It has two ways to create an observation:

- A synthetic observer CLI, which makes the whole flow testable without Bluetooth hardware.
- An optional ESP32 beacon and Python BLE gateway, which exercise a custom BLE advertisement format.

The implemented path looks like this:

    ESP32 beacon / synthetic observer
             |
             v
    Observer gateway
       | fetch owner's public key
       | encrypt the observation
       v
    Flask API
       |
       v
    SQLite stores encrypted reports
       |
       v
    Owner browser decrypts locally
       |
       v
    Map + location history

### Owner enrollment

The owner dashboard generates an RSA-3072 key pair in the browser using Web Crypto. It sends the public key to the API and downloads the private key as a local JSON key file.

The API never receives the private key. If the owner loses the key file, the API cannot recover it.

### Observer and report encryption

For each observation, the gateway:

1. Fetches the registered owner's public key.
2. Creates a synthetic or configured observer-location payload.
3. Generates a fresh AES-256-GCM content key and nonce.
4. Encrypts the payload.
5. Wraps the content key with RSA-OAEP using SHA-256.
6. Sends the encrypted envelope and limited metadata to the API.

The API validates the envelope structure and stores it in SQLite. It does not decrypt the coordinates.

The owner browser retrieves the envelope, unwraps the content key using the imported private key, decrypts the payload, checks that its device ID and metadata match the report record, and plots the location.

### Optional BLE beacon

The ESP32 sketch advertises an eight-byte HMAC-derived identifier under a custom lab service UUID. Its identifier changes every five minutes. The Python gateway recognises the current or previous identifier using a shared per-device secret in its local configuration.

This is our own protocol. The five-minute slot, HMAC domain string, service UUID, key format, and report encryption are not Apple's implementation.

The BLE gateway in this version uses configured coordinates as a stand-in for a location provider. It does not read GPS. That makes the radio and encryption path testable without pretending that the observer has a real location source.

## 7. Run it locally

The easiest route is Docker Compose for the API and dashboard, followed by the synthetic observer on your development machine.

Create two different random API tokens:

    cp .env.example .env
    openssl rand -hex 32
    openssl rand -hex 32

Put the first value in OWNER_API_TOKEN and the second in OBSERVER_API_TOKEN in the .env file. Do not commit that file.

Start the API:

    docker compose up --build -d

Open http://localhost:8000, connect with the owner token, enroll a device, and save the downloaded owner key file.

Install the observer requirements:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements-dev.txt

Submit a synthetic observation, using the device UUID displayed after enrollment:

    export OBSERVER_API_TOKEN='<observer token from .env>'
    python -m observer.simulate \
      --device-id '<device UUID>' \
      --latitude 12.9716 \
      --longitude 77.5946 \
      --accuracy 18

Refresh the dashboard. Import the owner key file when necessary, then load the latest reports. The coordinates should appear on the map and in the report history.

The values above are synthetic coordinates. The example does not access your laptop's GPS or read the location of an actual item.

For the optional ESP32 route, follow the hardware instructions in the repository. The gateway position is configured through environment variables in this release; a GPS receiver integration is a separate extension.

## 8. What this lab does not claim to solve

The repository is intentionally useful without being marketed as production-ready.

It currently uses a single-owner deployment with two shared bearer tokens, SQLite, a locally trusted observer, a custom BLE identifier, and an owner key file downloaded in plaintext PKCS#8 form.

It does not yet provide multi-user account management, per-gateway credentials, secure key storage, revocation, signed observer reports, complete replay protection, rate limiting, automatic retention, GPS provider integration, device attestation, anti-relay protection, or a production TLS deployment.

An observer with the shared credential can submit fabricated coordinates. The API can see device ID, observation time, accuracy, report size, and network metadata even though the coordinates are encrypted. A physically compromised ESP32 can expose its shared BLE secret.

These are documented engineering gaps, not features to quietly assume away.

## 9. Engineering lessons beyond item tracking

**Reuse infrastructure at the edge.** A low-power endpoint can outsource connectivity to nearby devices, but availability becomes opportunistic.

**Separate observation from transport.** The beacon emits a local signal, the observer contributes location context, and the service transports encrypted reports. Each boundary has a different trust model.

**Keep services blind when they do not need plaintext.** Routing encrypted data can reduce unnecessary access to sensitive information.

**Make freshness explicit.** Distributed systems must represent stale, missing, and delayed observations honestly.

**Treat abuse prevention as a system requirement.** A feature designed to find lost property can be misused. Privacy and safety need to exist in the architecture from the start.

**Make the implementation match the explanation.** Diagrams are useful, but a runnable report flow, persistent storage, observable API boundaries, tests, and explicit limitations make the engineering lesson verifiable.

## Conclusion

AirTag is a small radio endpoint backed by a large, privacy-aware distributed network. Bluetooth enables discovery; nearby devices contribute location context and connectivity; encrypted reports cross the network; UWB helps with nearby precision; and NFC supports a Lost Mode interaction.

The interesting engineering is in the composition of low-power hardware, opportunistic network coverage, cryptography, user experience, and safety controls.

Beacon Lab is not Apple's system. It is a practical way to explore some of the architectural ideas behind distributed location reporting without claiming access to Apple's private protocol.

The broader lesson is simple: a network can be smarter than its endpoint—but only when privacy, failure states, and abuse resistance are designed into the system.

## Sources and further reading

1. Apple — AirTag (2nd generation) announcement, 26 January 2026: https://www.apple.com/in/newsroom/2026/01/apple-introduces-new-airtag-with-expanded-range-and-improved-findability/
2. Apple Support — AirTag (2nd generation) technical specifications: https://support.apple.com/en-in/126203
3. Apple Support — original AirTag technical specifications: https://support.apple.com/en-us/111847
4. Apple Platform Security — Find My security: https://support.apple.com/guide/security/find-my-security-sec6cbc80fd0/web
5. Apple Support — Precision Finding on Apple Watch: https://support.apple.com/en-in/120373
6. Apple — Share Item Location, 11 November 2024: https://www.apple.com/newsroom/2024/11/apples-find-my-enables-sharing-location-of-lost-items-with-third-parties/
7. OpenHaystack research project: https://github.com/seemoo-lab/OpenHaystack
8. FindMy.py community project: https://github.com/malmeloo/FindMy.py
9. fonek independent prototype: https://github.com/lodjim/fonek
