import os
import base64
import hmac
import hashlib
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

FIELD_ENCRYPTION_KEY = "7iHP3zK9sWta7MKnhwdyCv6FqCXCBF/M+xTr0fbchig="
EMAIL_INDEX_KEY = "SUHOu4v4Qi4cZY0tHGr7yXVLyAqu2BsikdQbwiCqVfgt"
_enc_key = base64.b64decode(os.environ.get("FIELD_ENCRYPTION_KEY", FIELD_ENCRYPTION_KEY))  # 32 bytes
_index_key = base64.b64decode(os.environ.get("EMAIL_INDEX_KEY", EMAIL_INDEX_KEY))     # 32 bytes, different key   # 32 bytes, different key


def encrypt(plaintext: str) -> str:
    nonce = os.urandom(12)
    ct = AESGCM(_enc_key).encrypt(nonce, plaintext.encode(), None)
    return base64.b64encode(nonce + ct).decode()


def decrypt(token: str) -> str:
    raw = base64.b64decode(token)
    return AESGCM(_enc_key).decrypt(raw[:12], raw[12:], None).decode()


def blind_index(value: str) -> str:
    normalized = value.strip().lower()
    return hmac.new(_index_key, normalized.encode(), hashlib.sha256).hexdigest()