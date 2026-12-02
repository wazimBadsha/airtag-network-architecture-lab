import base64
import json
import os

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def b64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")

def encrypt_report(payload: dict, public_key_b64url: str) -> dict:
    public_der = base64.urlsafe_b64decode(
        public_key_b64url + "=" * (-len(public_key_b64url) % 4)
    )
    public_key = serialization.load_der_public_key(public_der)
    content_key = AESGCM.generate_key(bit_length=256)
    nonce = os.urandom(12)
    plaintext = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    ciphertext = AESGCM(content_key).encrypt(nonce, plaintext, None)
    wrapped_key = public_key.encrypt(
        content_key,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )
    return {
        "version": 1,
        "algorithm": "RSA-OAEP-256+A256GCM",
        "nonce": b64url(nonce),
        "ciphertext": b64url(ciphertext),
        "wrappedKey": b64url(wrapped_key),
    }
