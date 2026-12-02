import json
import os
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone

from observer.crypto import encrypt_report

def validate_observation(latitude: float, longitude: float, accuracy_meters: float) -> None:
    if isinstance(latitude, bool) or not isinstance(latitude, (int, float)) or not -90 <= latitude <= 90:
        raise ValueError("latitude must be between -90 and 90")
    if isinstance(longitude, bool) or not isinstance(longitude, (int, float)) or not -180 <= longitude <= 180:
        raise ValueError("longitude must be between -180 and 180")
    if isinstance(accuracy_meters, bool) or not isinstance(accuracy_meters, (int, float)) or not 0 <= accuracy_meters <= 100_000:
        raise ValueError("accuracy_meters must be between 0 and 100000")

def request_json(url: str, token: str, method: str = "GET", payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url, data=data, method=method,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"API returned HTTP {exc.code}: {detail}") from exc

def submit_observation(
    base_url: str, device_id: str, latitude: float, longitude: float,
    accuracy_meters: float, source: str = "synthetic",
) -> dict:
    validate_observation(latitude, longitude, accuracy_meters)
    observer_token = os.environ.get("OBSERVER_API_TOKEN")
    if not observer_token:
        raise RuntimeError("Set OBSERVER_API_TOKEN in the environment")
    public_key = request_json(
        f"{base_url.rstrip('/')}/api/devices/{device_id}/public-key", observer_token
    )["publicKey"]
    observed_at = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    report_id = str(uuid.uuid4())
    payload = {
        "schemaVersion": 1, "deviceId": device_id,
        "location": {"latitude": latitude, "longitude": longitude},
        "observedAt": observed_at, "accuracyMeters": accuracy_meters,
        "observationSource": source,
    }
    envelope = encrypt_report(payload, public_key)
    result = request_json(
        f"{base_url.rstrip('/')}/api/devices/{device_id}/reports",
        observer_token, method="POST",
        payload={"reportId": report_id, "observedAt": observed_at,
                 "accuracyMeters": accuracy_meters, "envelope": envelope},
    )
    return {"reportId": report_id, **result}
