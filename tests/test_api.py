import base64
import json
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app import create_app
from observer.client import validate_observation
from observer.crypto import encrypt_report

OWNER = "test-owner-token-long-enough-for-tests"
OBSERVER = "test-observer-token-long-enough-for-tests"

@pytest.fixture()
def client(tmp_path):
    app = create_app({
        "TESTING": True, "DATABASE_PATH": str(tmp_path / "test.sqlite3"),
        "OWNER_API_TOKEN": OWNER, "OBSERVER_API_TOKEN": OBSERVER,
    })
    return app.test_client()

def auth(token):
    return {"Authorization": f"Bearer {token}"}

def create_enrollment(client):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=3072)
    public_der = private_key.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    public_key = base64.urlsafe_b64encode(public_der).rstrip(b"=").decode("ascii")
    response = client.post("/api/devices", headers=auth(OWNER), json={
        "name": "Test luggage", "publicKey": public_key,
    })
    assert response.status_code == 201
    return response.get_json()["id"], private_key

def report_payload(device_id, private_key, report_id=None):
    observed = datetime.now(timezone.utc)
    observed_at = observed.isoformat(timespec="milliseconds").replace("+00:00", "Z")
    payload = {
        "schemaVersion": 1, "deviceId": device_id,
        "location": {"latitude": 12.9716, "longitude": 77.5946},
        "observedAt": observed_at, "accuracyMeters": 12,
        "observationSource": "test",
    }
    public_der = private_key.public_key().public_bytes(
        serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    public_b64 = base64.urlsafe_b64encode(public_der).rstrip(b"=").decode("ascii")
    return {
        "reportId": report_id or str(uuid.uuid4()),
        "observedAt": observed_at, "accuracyMeters": 12,
        "envelope": encrypt_report(payload, public_b64),
    }

def test_owner_enrolls_device_and_observer_fetches_public_key(client):
    device_id, _ = create_enrollment(client)
    response = client.get(f"/api/devices/{device_id}/public-key", headers=auth(OBSERVER))
    assert response.status_code == 200
    assert response.get_json()["algorithm"] == "RSA-OAEP-256"

def test_gateway_ingests_ciphertext_and_owner_can_decrypt(client):
    device_id, private_key = create_enrollment(client)
    response = client.post(
        f"/api/devices/{device_id}/reports", headers=auth(OBSERVER),
        json=report_payload(device_id, private_key),
    )
    assert response.status_code == 201
    result = client.get(
        f"/api/devices/{device_id}/reports", headers=auth(OWNER)
    ).get_json()["reports"][0]
    assert "latitude" not in json.dumps(result)
    envelope = result["envelope"]
    wrapped = base64.urlsafe_b64decode(envelope["wrappedKey"] + "===")
    key = private_key.decrypt(
        wrapped, padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()),
                              algorithm=hashes.SHA256(), label=None),
    )
    nonce = base64.urlsafe_b64decode(envelope["nonce"] + "===")
    ciphertext = base64.urlsafe_b64decode(envelope["ciphertext"] + "===")
    decoded = json.loads(AESGCM(key).decrypt(nonce, ciphertext, None))
    assert decoded["location"] == {"latitude": 12.9716, "longitude": 77.5946}
    assert decoded["observedAt"] == result["observedAt"]

def test_owner_and_observer_tokens_are_enforced(client):
    assert client.get("/api/devices").status_code == 401
    assert client.get("/api/devices", headers=auth(OBSERVER)).status_code == 401
    assert client.post("/api/devices", headers=auth(OBSERVER), json={}).status_code == 401

def test_old_observation_is_rejected(client):
    device_id, private_key = create_enrollment(client)
    payload = report_payload(device_id, private_key)
    payload["observedAt"] = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
    response = client.post(f"/api/devices/{device_id}/reports", headers=auth(OBSERVER), json=payload)
    assert response.status_code == 400
    assert "too old" in response.get_json()["error"]

def test_duplicate_report_id_is_rejected(client):
    device_id, private_key = create_enrollment(client)
    payload = report_payload(device_id, private_key)
    route = f"/api/devices/{device_id}/reports"
    assert client.post(route, headers=auth(OBSERVER), json=payload).status_code == 201
    assert client.post(route, headers=auth(OBSERVER), json=payload).status_code == 409

def test_invalid_observer_coordinates_are_rejected():
    for args in ((91, 0, 2), (0, -181, 2), (0, 0, -1), (0, 0, 100001)):
        with pytest.raises(ValueError):
            validate_observation(*args)

def test_bad_key_is_rejected_and_unknown_device_is_not_found(client):
    response = client.post("/api/devices", headers=auth(OWNER), json={
        "name": "Invalid", "publicKey": "not-a-key",
    })
    assert response.status_code == 400
    assert client.get(f"/api/devices/{uuid.uuid4()}/reports", headers=auth(OWNER)).status_code == 404

def test_health_and_device_input_validation(client):
    assert client.get("/healthz").get_json()["status"] == "ok"
    assert client.post("/api/devices", headers=auth(OWNER), json={
        "name": " ", "publicKey": "invalid",
    }).status_code == 400
