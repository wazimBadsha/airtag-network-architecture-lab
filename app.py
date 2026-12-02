from __future__ import annotations

import base64
import hmac
import json
import os
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps
from pathlib import Path
from typing import Any, Callable

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from flask import Flask, current_app, g, jsonify, request, send_from_directory
from werkzeug.exceptions import BadRequest

ROOT = Path(__file__).resolve().parent
SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS devices (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL CHECK(length(name) BETWEEN 1 AND 80),
    public_key TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reports (
    id TEXT PRIMARY KEY,
    device_id TEXT NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
    observed_at TEXT NOT NULL,
    received_at TEXT NOT NULL,
    accuracy_m REAL NOT NULL CHECK(accuracy_m >= 0 AND accuracy_m <= 100000),
    envelope TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_reports_device_observed ON reports(device_id, observed_at DESC);
"""

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

def iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

def parse_timestamp(value: Any) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError("observedAt must be an ISO-8601 timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("observedAt must be a valid ISO-8601 timestamp") from exc
    if parsed.tzinfo is None:
        raise ValueError("observedAt must include a timezone")
    return parsed.astimezone(timezone.utc)

def b64url_decode(value: str) -> bytes:
    if not isinstance(value, str) or not value or len(value) > 100_000:
        raise ValueError("invalid base64url value")
    try:
        return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
    except Exception as exc:
        raise ValueError("invalid base64url value") from exc

def valid_public_key(encoded: Any) -> str:
    if not isinstance(encoded, str) or len(encoded) > 20_000:
        raise ValueError("publicKey must be a base64url-encoded DER public key")
    try:
        key = serialization.load_der_public_key(b64url_decode(encoded))
    except Exception as exc:
        raise ValueError("publicKey is not a valid DER public key") from exc
    if not isinstance(key, rsa.RSAPublicKey) or key.key_size < 3072:
        raise ValueError("publicKey must be an RSA key of at least 3072 bits")
    if key.public_numbers().e != 65537:
        raise ValueError("publicKey must use public exponent 65537")
    return encoded

def validate_envelope(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict) or value.get("version") != 1 or value.get("algorithm") != "RSA-OAEP-256+A256GCM":
        raise ValueError("unsupported envelope version or algorithm")
    for field in ("nonce", "ciphertext", "wrappedKey"):
        if not isinstance(value.get(field), str) or not value[field]:
            raise ValueError(f"envelope.{field} is required")
    nonce = b64url_decode(value["nonce"])
    ciphertext = b64url_decode(value["ciphertext"])
    wrapped = b64url_decode(value["wrappedKey"])
    if len(nonce) != 12:
        raise ValueError("AES-GCM nonce must be 12 bytes")
    if len(ciphertext) < 16 or len(ciphertext) > 48_000:
        raise ValueError("ciphertext size is outside the accepted range")
    if len(wrapped) != 384:
        raise ValueError("wrappedKey must contain a 3072-bit RSA ciphertext")
    return {field: value[field] for field in ("version", "algorithm", "nonce", "ciphertext", "wrappedKey")}

def get_db() -> sqlite3.Connection:
    if "db" not in g:
        db_path = current_app.config["DATABASE_PATH"]
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(db_path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        g.db = connection
    return g.db

def require_token(kind: str) -> Callable:
    config_key = "OWNER_API_TOKEN" if kind == "owner" else "OBSERVER_API_TOKEN"
    def decorator(function: Callable) -> Callable:
        @wraps(function)
        def wrapper(*args: Any, **kwargs: Any):
            expected = current_app.config[config_key]
            supplied = request.headers.get("Authorization", "")
            token = supplied[7:] if supplied.startswith("Bearer ") else ""
            if not token or not hmac.compare_digest(token, expected):
                return jsonify(error="unauthorized"), 401
            return function(*args, **kwargs)
        return wrapper
    return decorator

def json_body() -> dict[str, Any]:
    if not request.is_json:
        raise ValueError("Content-Type must be application/json")
    value = request.get_json(silent=False)
    if not isinstance(value, dict):
        raise ValueError("request body must be a JSON object")
    return value

def create_app(test_config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__, static_folder="web", static_url_path="/assets")
    app.config.from_mapping(
        DATABASE_PATH=os.environ.get("DATABASE_PATH", str(ROOT / "data" / "tracker.sqlite3")),
        OWNER_API_TOKEN=os.environ.get("OWNER_API_TOKEN", ""),
        OBSERVER_API_TOKEN=os.environ.get("OBSERVER_API_TOKEN", ""),
        MAX_CONTENT_LENGTH=64 * 1024,
        MAX_REPORT_AGE_SECONDS=int(os.environ.get("MAX_REPORT_AGE_SECONDS", "86400")),
        MAX_FUTURE_SKEW_SECONDS=int(os.environ.get("MAX_FUTURE_SKEW_SECONDS", "300")),
    )
    if test_config:
        app.config.update(test_config)
    owner_token = app.config["OWNER_API_TOKEN"]
    observer_token = app.config["OBSERVER_API_TOKEN"]
    if not isinstance(owner_token, str) or len(owner_token) < 32 or owner_token.startswith("replace-with-"):
        raise RuntimeError("OWNER_API_TOKEN must be a generated secret containing at least 32 characters")
    if not isinstance(observer_token, str) or len(observer_token) < 32 or observer_token.startswith("replace-with-"):
        raise RuntimeError("OBSERVER_API_TOKEN must be a generated secret containing at least 32 characters")
    if hmac.compare_digest(owner_token, observer_token):
        raise RuntimeError("OWNER_API_TOKEN and OBSERVER_API_TOKEN must be different")
    if app.config["MAX_REPORT_AGE_SECONDS"] < 1 or app.config["MAX_FUTURE_SKEW_SECONDS"] < 0:
        raise RuntimeError("Report timestamp validation settings are invalid")
    database_path = Path(app.config["DATABASE_PATH"])
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.executescript(SCHEMA)

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' https://unpkg.com; "
            "style-src 'self' 'unsafe-inline' https://unpkg.com; "
            "img-src 'self' data: https://*.tile.openstreetmap.org; "
            "connect-src 'self'; font-src 'self' data: https://unpkg.com; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'none'"
        )
        if request.path.startswith("/api/") or request.path == "/":
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.teardown_appcontext
    def close_db(_error: Exception | None = None) -> None:
        connection = g.pop("db", None)
        if connection is not None:
            connection.close()

    @app.errorhandler(413)
    def request_too_large(_error: Exception):
        return jsonify(error="request body exceeds 64 KiB"), 413

    @app.errorhandler(ValueError)
    def invalid_request(error: ValueError):
        return jsonify(error=str(error)), 400

    @app.errorhandler(BadRequest)
    def malformed_json(_error: BadRequest):
        return jsonify(error="request body contains invalid JSON"), 400

    @app.get("/")
    def dashboard():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/healthz")
    def health():
        return jsonify(status="ok")

    @app.get("/api/devices")
    @require_token("owner")
    def list_devices():
        rows = get_db().execute("SELECT id, name, created_at FROM devices ORDER BY created_at DESC").fetchall()
        return jsonify(devices=[dict(row) for row in rows])

    @app.post("/api/devices")
    @require_token("owner")
    def create_device():
        body = json_body()
        name = body.get("name")
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 80:
            raise ValueError("name must contain 1 to 80 characters")
        public_key = valid_public_key(body.get("publicKey"))
        device_id = str(uuid.uuid4())
        created_at = iso_utc(utc_now())
        db = get_db()
        db.execute(
            "INSERT INTO devices(id, name, public_key, created_at) VALUES (?, ?, ?, ?)",
            (device_id, name.strip(), public_key, created_at),
        )
        db.commit()
        return jsonify(id=device_id, name=name.strip(), createdAt=created_at), 201

    @app.get("/api/devices/<device_id>/public-key")
    @require_token("observer")
    def get_device_public_key(device_id: str):
        row = get_db().execute("SELECT public_key FROM devices WHERE id = ?", (device_id,)).fetchone()
        if row is None:
            return jsonify(error="device not found"), 404
        return jsonify(publicKey=row["public_key"], algorithm="RSA-OAEP-256")

    @app.post("/api/devices/<device_id>/reports")
    @require_token("observer")
    def ingest_report(device_id: str):
        db = get_db()
        if db.execute("SELECT 1 FROM devices WHERE id = ?", (device_id,)).fetchone() is None:
            return jsonify(error="device not found"), 404
        body = json_body()
        try:
            report_id = str(uuid.UUID(str(body.get("reportId"))))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("reportId must be a UUID") from exc
        observed = parse_timestamp(body.get("observedAt"))
        now = utc_now()
        if observed < now - timedelta(seconds=app.config["MAX_REPORT_AGE_SECONDS"]):
            raise ValueError("observation is too old")
        if observed > now + timedelta(seconds=app.config["MAX_FUTURE_SKEW_SECONDS"]):
            raise ValueError("observation timestamp is too far in the future")
        accuracy = body.get("accuracyMeters")
        if isinstance(accuracy, bool) or not isinstance(accuracy, (int, float)) or not 0 <= accuracy <= 100_000:
            raise ValueError("accuracyMeters must be between 0 and 100000")
        envelope = validate_envelope(body.get("envelope"))
        try:
            db.execute(
                """INSERT INTO reports(id, device_id, observed_at, received_at, accuracy_m, envelope)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (report_id, device_id, iso_utc(observed), iso_utc(now), float(accuracy),
                 json.dumps(envelope, separators=(",", ":"), sort_keys=True)),
            )
            db.commit()
        except sqlite3.IntegrityError as exc:
            if "UNIQUE constraint failed: reports.id" in str(exc):
                return jsonify(error="duplicate reportId"), 409
            raise
        return jsonify(reportId=report_id, receivedAt=iso_utc(now)), 201

    @app.get("/api/devices/<device_id>/reports")
    @require_token("owner")
    def list_reports(device_id: str):
        db = get_db()
        if db.execute("SELECT 1 FROM devices WHERE id = ?", (device_id,)).fetchone() is None:
            return jsonify(error="device not found"), 404
        try:
            limit = int(request.args.get("limit", "100"))
        except ValueError as exc:
            raise ValueError("limit must be an integer") from exc
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        rows = db.execute(
            """SELECT id, observed_at, received_at, accuracy_m, envelope
               FROM reports WHERE device_id = ? ORDER BY observed_at DESC LIMIT ?""",
            (device_id, limit),
        ).fetchall()
        reports = [{
            "reportId": row["id"], "observedAt": row["observed_at"],
            "receivedAt": row["received_at"], "accuracyMeters": row["accuracy_m"],
            "envelope": json.loads(row["envelope"]),
        } for row in rows]
        return jsonify(reports=reports)

    return app

if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")), threaded=True)
