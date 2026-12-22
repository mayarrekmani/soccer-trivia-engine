import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.limits import OTHER_PER_MINUTE, visitor
from app.main import app


def test_R403_too_many_requests_are_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "rate_limit", True)
    monkeypatch.setattr("app.limits.time.time", lambda: 1_000_000.0)
    client = TestClient(app)
    codes = [client.get("/nothing").status_code for _ in range(OTHER_PER_MINUTE + 1)]
    assert codes[-2:] == [404, 429]


def test_R403_forwarded_address_needs_the_proxy_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "proxy_secret", "s3cret")
    scope = {"type": "http", "client": ("10.0.0.1", 1), "headers": [(b"x-visitor-ip", b"1.2.3.4")]}
    assert visitor(scope) == "10.0.0.1"
    scope["headers"].append((b"x-proxy-secret", b"s3cret"))
    assert visitor(scope) == "1.2.3.4"
