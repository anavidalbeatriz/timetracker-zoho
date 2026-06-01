import pytest
from fastapi.testclient import TestClient

from timetracker.config import Settings
from timetracker.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    csv_path = tmp_path / "Timelogs.csv"

    def fake_get_settings() -> Settings:
        return Settings(timelogs_csv_path=csv_path)

    monkeypatch.setattr("timetracker.main.get_settings", fake_get_settings)
    return TestClient(app)


def test_health(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_get_timelogs_empty(client: TestClient) -> None:
    r = client.get("/api/timelogs")
    assert r.status_code == 200
    data = r.json()
    assert data["rows"] == []
    assert data["stats"]["row_count"] == 0
