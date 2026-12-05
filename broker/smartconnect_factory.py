"""Build Angel SmartConnect with real ClientPublicIP / LocalIP / MAC (PLAN_V2 V0-7 / R7)."""

from __future__ import annotations

import logging
import socket
import uuid
from datetime import UTC, datetime
from typing import Any

from config.settings import get_settings

log = logging.getLogger(__name__)

_SDK_LOGGERS = (
    "logzero",
    "logzero_default",
    "SmartApi",
    "SmartApi.smartConnect",
    "smartConnect",
    "smartapi",
)


def silence_smartapi_loggers() -> None:
    """Mute SDK/logzero loggers — 1.5.5 dumps PIN/TOTP/API key on failed calls (R7)."""
    for name in _SDK_LOGGERS:
        lg = logging.getLogger(name)
        lg.handlers.clear()
        lg.addHandler(logging.NullHandler())
        lg.setLevel(logging.CRITICAL)
        lg.propagate = False
    try:
        import logzero

        logzero.logger.handlers.clear()
        logzero.logger.addHandler(logging.NullHandler())
        logzero.logger.setLevel(logging.CRITICAL)
        logzero.logger.propagate = False
    except ImportError:
        pass


def totp_now_utc(secret: str) -> str:
    """TOTP from UTC wall time so TZ env cannot shift the code (V0-9 / R7)."""
    import pyotp

    return pyotp.TOTP(secret).at(datetime.now(UTC))


def local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def mac_address() -> str:
    node = uuid.getnode()
    return ":".join(f"{(node >> ele) & 0xFF:02x}" for ele in range(40, -1, -8))


def public_ip_for_headers() -> str:
    """Prefer expected_static_ip (registered with Angel); else leave empty for SDK."""
    settings = get_settings()
    return (settings.expected_static_ip or "").strip()


def apply_ip_headers(api: Any) -> dict[str, str]:
    """Stamp the three headers Angel expects; return what we set (for tests)."""
    headers = {
        "X-ClientPublicIP": public_ip_for_headers() or "127.0.0.1",
        "X-ClientLocalIP": local_ip(),
        "X-MACAddress": mac_address(),
    }
    # smartapi-python keeps a requests session on several attribute names across versions
    for attr in ("_session", "session", "reqsession"):
        sess = getattr(api, attr, None)
        if sess is not None and hasattr(sess, "headers"):
            sess.headers.update(headers)
            break
    for key, val in headers.items():
        try:
            setattr(api, key.replace("-", "_").lower(), val)
        except Exception:  # noqa: BLE001
            pass
    # Common SmartConnect fields (1.4/1.5)
    for attr, key in (
        ("clientPublicIp", "X-ClientPublicIP"),
        ("clientLocalIp", "X-ClientLocalIP"),
        ("clientMacAddress", "X-MACAddress"),
        ("public_ip", "X-ClientPublicIP"),
        ("local_ip", "X-ClientLocalIP"),
        ("macAddress", "X-MACAddress"),
    ):
        if hasattr(api, attr) or True:
            try:
                setattr(api, attr, headers[key])
            except Exception:  # noqa: BLE001
                pass
    log.info(
        "angel headers public=%s local=%s mac=…%s",
        headers["X-ClientPublicIP"],
        headers["X-ClientLocalIP"],
        headers["X-MACAddress"][-5:],
    )
    return headers


def build_smart_connect() -> Any:
    """Construct SmartConnect only after the four credentials are present (NSE-003).

    Silence the SDK first so a failed login cannot log the PIN or TOTP (R7).
    TOTP itself is computed by ``totp_now_utc`` at the call site.
    """
    from SmartApi import SmartConnect

    from config.broker_secrets import load_broker_secrets

    silence_smartapi_loggers()
    # Raises before the SDK is constructed when the key, code, MPIN or TOTP seed is missing.
    secrets = load_broker_secrets()
    api = SmartConnect(secrets.api_key)
    apply_ip_headers(api)
    return api
