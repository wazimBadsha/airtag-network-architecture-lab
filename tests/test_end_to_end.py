import base64
import json
import sqlite3
import threading
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from werkzeug.serving import make_server

from app import create_app
from observer.client import request_json, submit_observation

OWNER = "http-e2e-owner-token-long-enough-for-tests"
OBSERVER = "http-e2e-observer-token-long-enough-for-tests"


def _post_json(url: str, token: str, payload: dict) -> tuple[int, dict]:
    request = Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        return error.code, json.loads(error.read().decode("utf-8"))


def _register_device(base_url: str) -> tuple[str, rsa.RSAPrivateKey]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    public_der = private_key.public_key().public_bytes(
        serialization.Encoding.DER,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    public_key = base64.urlsafe_b64encode(public_der).rstrip(b"=").decode("ascii")
    status, body = _post_json(
        f"{base_url}/api/devices",
        OWNER,
        {"name": "HTTP E2E test beacon", "publicKey": public_key},
    )
    assert status == 201, body
    return body["id"], private_key


def _decrypt_envelope(envelope: dict, private_key: rsa.RSAPrivateKey) -> dict:
    wrapped_key = base64.urlsafe_b64decode(
        envelope["wrappedKey"] + "=" * (-len(envelope["wrappedKey"]) % 4)
    )
    content_key = private_key.decrypt(
        wrapped_key,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )
    nonce = base64.urlsafe_b64decode(
        envelope["nonce"] + "=" * (-len(envelope["nonce"]) % 4)
    )
    ciphertext = base64.urlsafe_b64decode(
        envelope["ciphertext"] + "=" * (-len(envelope["ciphertext"]) % 4)
    )
    return json.loads(AESGCM(content_key).decrypt(nonce, ciphertext, None))


def test_observer_to_owner_flow_over_http_and_sqlite_persistence(tmp_path: Path, monkeypatch):
    database_path = tmp_path / "end-to-end.sqlite3"
    config = {
        "TESTING": True,
        "DATABASE_PATH": str(database_path),
        "OWNER_API_TOKEN": OWNER,
        "OBSERVER_API_TOKEN": OBSERVER,
    }
    app = create_app(config)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"

    try:
        monkeypatch.setenv("OBSERVER_API_TOKEN", OBSERVER)
        device_id, owner_private_key = _register_device(base_url)

        # The repository's real observer client fetches the registered public key,
        # encrypts a synthetic location, and sends the envelope over HTTP.
        submitted = submit_observation(
            base_url,
            device_id,
            latitude=12.9716,
            longitude=77.5946,
            accuracy_meters=18.0,
            source="synthetic-http-e2e",
        )
        assert submitted["reportId"]

        # The owner API returns the ciphertext envelope, not plaintext coordinates.
        result = request_json(
            f"{base_url}/api/devices/{device_id}/reports?limit=10",
            OWNER,
        )
        assert len(result["reports"]) == 1
        wire_report = json.dumps(result["reports"][0])
        assert "latitude" not in wire_report
        assert "longitude" not in wire_report
        assert "12.9716" not in wire_report
        assert "77.5946" not in wire_report

        # Only the owner's private key can recover the original synthetic payload.
        report = result["reports"][0]
        payload = _decrypt_envelope(report["envelope"], owner_private_key)
        assert payload["deviceId"] == device_id
        assert payload["location"] == {"latitude": 12.9716, "longitude": 77.5946}
        assert payload["accuracyMeters"] == 18.0
        assert payload["observationSource"] == "synthetic-http-e2e"
        assert payload["observedAt"] == report["observedAt"]

        # Confirm the persisted SQLite envelope also contains no coordinate plaintext.
        with sqlite3.connect(database_path) as connection:
            stored = connection.execute(
                "SELECT envelope FROM reports WHERE id = ?",
                (submitted["reportId"],),
            ).fetchone()
        assert stored is not None
        assert "12.9716" not in stored[0]
        assert "77.5946" not in stored[0]

        # Verify role separation at the real HTTP boundary.
        with pytest.raises(RuntimeError, match="HTTP 401"):
            request_json(f"{base_url}/api/devices", OBSERVER)
        with pytest.raises(RuntimeError, match="HTTP 401"):
            request_json(
                f"{base_url}/api/devices/{device_id}/public-key",
                OWNER,
            )
    finally:
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)

    # Recreate the app against the same SQLite database to verify restart persistence.
    restarted_app = create_app(config)
    response = restarted_app.test_client().get(
        f"/api/devices/{device_id}/reports",
        headers={"Authorization": f"Bearer {OWNER}"},
    )
    assert response.status_code == 200
    persisted_reports = response.get_json()["reports"]
    assert len(persisted_reports) == 1
    assert persisted_reports[0]["reportId"] == submitted["reportId"]
    assert persisted_reports[0]["envelope"] == report["envelope"]
