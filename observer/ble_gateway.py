#!/usr/bin/env python3
"""Optional BLE observer for this lab's ESP32 beacon format.

The gateway matches an 8-byte rotating HMAC identifier against secrets held locally
in observer/devices.json. Coordinates are configured for the lab; no GPS is queried.
"""
import argparse
import asyncio
import hashlib
import hmac
import json
import os
import time
from pathlib import Path

from bleak import BleakScanner
from observer.client import submit_observation

SERVICE_UUID = "12345678-1234-5678-1234-56789abcdef0"
ROTATION_SECONDS = 300

def expected_eids(secret: bytes, now: int) -> set[bytes]:
    slot = now // ROTATION_SECONDS
    return {
        hmac.new(
            secret, b"airtag-lab:beacon:v1:" + str(candidate).encode("ascii"),
            hashlib.sha256,
        ).digest()[:8]
        for candidate in (slot, slot - 1)
    }

def read_devices(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("devices.json must contain a list")
    for entry in data:
        secret_hex = entry.pop("secretHex", "")
        if len(secret_hex) != 64:
            raise ValueError("each device secretHex must contain 64 hex characters")
        entry["secret"] = bytes.fromhex(secret_hex)
    return data

async def run(args) -> None:
    devices = read_devices(Path(args.config))
    latitude = float(os.environ["OBSERVER_LATITUDE"])
    longitude = float(os.environ["OBSERVER_LONGITUDE"])
    accuracy = float(os.environ.get("OBSERVER_ACCURACY_METERS", "50"))
    last_reported: dict[str, float] = {}
    loop = asyncio.get_running_loop()

    async def submit(device_id: str) -> None:
        try:
            result = await asyncio.to_thread(
                submit_observation, args.base_url, device_id, latitude, longitude,
                accuracy, "esp32-ble-gateway",
            )
            print(f"Observed {device_id}; report {result['reportId']} accepted")
        except Exception as error:
            print(f"Could not submit observation for {device_id}: {error}")

    def on_detection(_device, advertisement):
        advertised = advertisement.service_data.get(SERVICE_UUID)
        if advertised is None:
            advertised = advertisement.service_data.get(SERVICE_UUID.lower())
        if not advertised or len(advertised) != 8:
            return
        now = int(time.time())
        for entry in devices:
            if advertised in expected_eids(entry["secret"], now):
                device_id = entry["deviceId"]
                if time.monotonic() - last_reported.get(device_id, 0) < args.cooldown:
                    return
                last_reported[device_id] = time.monotonic()
                loop.call_soon_threadsafe(asyncio.create_task, submit(device_id))
                return

    scanner = BleakScanner(detection_callback=on_detection, service_uuids=[SERVICE_UUID])
    await scanner.start()
    print(f"BLE gateway running; configured observer position {latitude}, {longitude}")
    try:
        while True:
            await asyncio.sleep(1)
    finally:
        await scanner.stop()

def main() -> None:
    parser = argparse.ArgumentParser(description="Scan the lab's ESP32 rotating BLE beacons.")
    parser.add_argument("--base-url", default="http://localhost:8000")
    parser.add_argument("--config", default="observer/devices.json")
    parser.add_argument("--cooldown", type=int, default=60)
    args = parser.parse_args()
    asyncio.run(run(args))

if __name__ == "__main__":
    main()
