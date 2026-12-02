# ESP32 BLE beacon (optional hardware path)

This sketch broadcasts an **independent lab identifier**, not an Apple AirTag or Find My advertisement. It uses a custom service UUID and an eight-byte HMAC-SHA-256 identifier that changes every five minutes.

## Requirements

- ESP32 board supported by the Arduino-ESP32 core.
- Arduino IDE or PlatformIO with the ESP32 BLE library available in the core.
- Wi-Fi connection for UTC/NTP time synchronization at boot.
- A random 32-byte secret shared only between the ESP32 and the local BLE gateway configuration.

## Pairing steps

1. Start Beacon Lab and enroll a device in the owner dashboard. Save the generated owner key file.
2. Copy the generated device UUID from the dashboard's device list/API response.
3. Generate a tag secret: `openssl rand -hex 32`.
4. Put that same 64-character hex value in `BEACON_SECRET_HEX` in `rotating_beacon.ino` and the matching `secretHex` in a local copy of `observer/devices.example.json` named `observer/devices.json`.
5. Set the device UUID in that JSON file. Never commit the populated file or share the secret.
6. Set `WIFI_SSID` and `WIFI_PASSWORD` in the sketch so the ESP32 can synchronize UTC time at boot. Do not commit a sketch containing real Wi-Fi credentials or secrets.
7. Compile and flash the sketch. After time synchronization, it advertises the current five-minute slot identifier.
8. Configure the observer gateway's coordinates and token environment variables, then run the BLE gateway as described in the main README.

The gateway's configured coordinates are a lab stand-in for a location provider. They are **not** read from GPS. The tag has no location sensor in this example. The identifier is pseudonymous, not a full secure ranging protocol; a compromised tag exposes its shared secret. Rotate the secret by re-enrolling and reflashing both sides.

Hardware build and radio behavior are not covered by the software CI workflow. Validate your board, Arduino-ESP32 core version, BLE API compatibility, antenna, and local radio regulations before relying on the sketch.
