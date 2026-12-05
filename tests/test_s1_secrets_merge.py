"""Paper-stack merge keeps NSE-003: no SmartConnect until all four credentials exist."""

from __future__ import annotations

import pytest

from config.broker_secrets import BrokerSecretsMissing
from config.settings import reset_settings_cache


def test_build_smart_connect_refuses_before_the_sdk(monkeypatch):
    for name in ("ANGEL_API_KEY", "ANGEL_CLIENT_CODE", "ANGEL_PIN", "ANGEL_TOTP_SECRET"):
        monkeypatch.delenv(name, raising=False)
    reset_settings_cache()
    constructed: list[str] = []

    class Boom:
        def __init__(self, *_args, **_kwargs):
            constructed.append("yes")

    monkeypatch.setattr("SmartApi.SmartConnect", Boom)
    from broker.smartconnect_factory import build_smart_connect

    with pytest.raises(BrokerSecretsMissing):
        build_smart_connect()
    assert constructed == []
