import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """A SplitBill app backed by a fresh sqlite file for every test."""
    monkeypatch.setenv("SPLITBILL_DB", str(tmp_path / "splitbill.db"))
    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture()
def make_group(client):
    """Create a group and return its id; default roster Dev, Rhea, Asha."""

    def _make(name="Trip", participants=None):
        people = participants if participants is not None else ["Dev", "Rhea", "Asha"]
        response = client.post("/groups", json={"name": name, "participants": people})
        assert response.status_code == 201
        return response.json()["id"]

    return _make
