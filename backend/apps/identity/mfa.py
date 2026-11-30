import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote


def generate_totp_secret(length_bytes: int = 20) -> str:
    raw = secrets.token_bytes(length_bytes)
    return base64.b32encode(raw).decode("ascii").rstrip("=")


def build_otpauth_uri(email: str, secret: str, issuer: str = "Healing Tourism") -> str:
    label = quote(f"{issuer}:{email}")
    return f"otpauth://totp/{label}?secret={secret}&issuer={quote(issuer)}&digits=6&period=30"


def _hotp(secret: str, counter: int, digits: int = 6) -> str:
    padded = secret.strip().upper()
    padded += "=" * ((8 - len(padded) % 8) % 8)
    key = base64.b32decode(padded, casefold=True)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(code_int % (10**digits)).zfill(digits)


def verify_totp_code(
    secret: str,
    code: str,
    *,
    last_timestep: int | None = None,
    window: int = 1,
    now: float | None = None,
) -> tuple[bool, int | None]:
    clean = (code or "").strip()
    if not secret or len(clean) != 6 or not clean.isdigit():
        return False, None
    current_step = int((now if now is not None else time.time()) // 30)
    for offset in range(-window, window + 1):
        step = current_step + offset
        if step < 0:
            continue
        if last_timestep is not None and step <= last_timestep:
            continue
        expected = _hotp(secret, step)
        if hmac.compare_digest(clean, expected):
            return True, step
    return False, None
