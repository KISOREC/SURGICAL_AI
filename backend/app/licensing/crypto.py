"""Asymmetric Ed25519 entitlement signing/verification and activation key hashing."""

from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

from app.core.config import Settings

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


class EntitlementVerificationError(ValueError):
    """Raised when an entitlement signature is invalid, malformed, or expired."""


def _b64u_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64u_decode(text: str) -> bytes:
    pad = "=" * ((4 - len(text) % 4) % 4)
    return base64.urlsafe_b64decode((text + pad).encode("ascii"))


def normalize_activation_key(raw_key: str) -> str:
    cleaned = "".join(ch for ch in raw_key.upper().strip() if ch.isalnum())
    return cleaned


def format_activation_key_hint(raw_key: str) -> str:
    norm = normalize_activation_key(raw_key)
    suffix = norm[-4:] if len(norm) >= 4 else norm
    return f"****-{suffix}"


def generate_activation_key(prefix: str = "SURG") -> str:
    """Generate a high-entropy formatted license key (16 random base32 chars = ~80 bits)."""
    groups = [
        "".join(secrets.choice(ALPHABET) for _ in range(4))
        for _ in range(4)
    ]
    return f"{prefix}-" + "-".join(groups)


def hash_activation_key(raw_key: str, pepper: str) -> str:
    """Hash activation keys with HMAC-SHA256 at rest so raw keys are never stored."""
    normalized = normalize_activation_key(raw_key)
    return hmac.new(
        pepper.encode("utf-8"),
        normalized.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def ensure_signing_keypair(settings: Settings) -> tuple[Ed25519PrivateKey, Ed25519PublicKey]:
    """Load or generate an Ed25519 keypair strictly inside local gitignored storage."""
    priv_path = settings.resolved_private_key_path
    pub_path = settings.resolved_public_key_path
    priv_path.parent.mkdir(parents=True, exist_ok=True)
    pub_path.parent.mkdir(parents=True, exist_ok=True)

    if priv_path.is_file():
        priv = serialization.load_pem_private_key(
            priv_path.read_bytes(), password=None
        )
        if not isinstance(priv, Ed25519PrivateKey):
            raise RuntimeError("Configured license signing key is not an Ed25519 private key.")
        pub = priv.public_key()
        if not pub_path.is_file():
            pub_path.write_bytes(
                pub.public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo,
                )
            )
        return priv, pub

    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key()
    priv_bytes = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_bytes = pub.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    priv_path.write_bytes(priv_bytes)
    try:
        os.chmod(priv_path, 0o600)
    except OSError:
        pass
    pub_path.write_bytes(pub_bytes)
    return priv, pub


def load_public_key(settings: Settings) -> Ed25519PublicKey:
    """Load only the public verification key (used by application access-control verifier)."""
    pub_path = settings.resolved_public_key_path
    if not pub_path.is_file():
        _priv, pub = ensure_signing_keypair(settings)
        return pub
    pub = serialization.load_pem_public_key(pub_path.read_bytes())
    if not isinstance(pub, Ed25519PublicKey):
        raise RuntimeError("Configured public verification key is not Ed25519.")
    return pub


def get_public_key_pem(settings: Settings) -> str:
    pub = load_public_key(settings)
    return pub.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("ascii")


def sign_entitlement_token(payload: dict[str, Any], settings: Settings) -> str:
    """Sign entitlement claims with the server-side private Ed25519 key."""
    priv, _pub = ensure_signing_keypair(settings)
    header = {"alg": "Ed25519", "typ": "SAI-ENTITLEMENT-V1"}
    header_b64 = _b64u_encode(json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    payload_b64 = _b64u_encode(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    sig = priv.sign(signing_input)
    return f"{header_b64}.{payload_b64}.{_b64u_encode(sig)}"


def verify_entitlement_token(
    token: str,
    settings: Settings,
    *,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Verify an entitlement token solely using the public Ed25519 verification key."""
    if not token or token.count(".") != 2:
        raise EntitlementVerificationError("Malformed signed entitlement token.")
    header_b64, payload_b64, sig_b64 = token.split(".")
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    try:
        sig = _b64u_decode(sig_b64)
        payload = json.loads(_b64u_decode(payload_b64).decode("utf-8"))
    except Exception as exc:
        raise EntitlementVerificationError(f"Unable to decode entitlement token: {exc}") from exc

    if not isinstance(payload, dict):
        raise EntitlementVerificationError("Entitlement payload must be a JSON object.")

    pub = load_public_key(settings)
    try:
        pub.verify(sig, signing_input)
    except InvalidSignature as exc:
        raise EntitlementVerificationError("Invalid Ed25519 entitlement signature.") from exc

    exp = payload.get("exp")
    check_now = now_utc or datetime.now(timezone.utc)
    if not isinstance(exp, (int, float)) or check_now.timestamp() > float(exp):
        raise EntitlementVerificationError("Signed entitlement token has expired or offline grace window elapsed.")

    return payload
