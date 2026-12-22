from fastapi.testclient import TestClient


def test_R400_health_and_meta(client: TestClient) -> None:
    assert client.get("/health").json() == {"status": "ok"}
    meta = client.get("/meta").json()
    assert meta["players"] == 200
    assert meta["imported_at"]
