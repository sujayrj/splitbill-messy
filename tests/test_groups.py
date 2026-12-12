import os

from fastapi.testclient import TestClient

from app.main import create_app


def test_creates_a_group(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    response = client.post(
        "/groups",
        json={"name": "Friday dinner", "participants": ["Dev", "Rhea", "Asha"]},
    )
    assert response.status_code == 201
    assert response.json()["name"] == "Friday dinner"


def test_create_returns_id_and_participants(client):
    response = client.post(
        "/groups", json={"name": "Trip", "participants": ["Dev", "Rhea", "Asha"]}
    )
    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["name"] == "Trip"
    assert body["participants"] == ["Dev", "Rhea", "Asha"]


def test_get_group_round_trips_stored_participants(client, make_group):
    group_id = make_group(name="Trip", participants=["Dev", "Rhea", "Asha"])
    response = client.get(f"/groups/{group_id}")
    assert response.status_code == 200
    assert response.json()["id"] == group_id
    assert response.json()["name"] == "Trip"
    assert response.json()["participants"] == ["Dev", "Rhea", "Asha"]


def test_create_assigns_distinct_sequential_ids(client):
    first = client.post(
        "/groups", json={"name": "Dinner", "participants": ["Dev", "Rhea"]}
    )
    second = client.post(
        "/groups", json={"name": "Movie", "participants": ["Asha"]}
    )
    assert first.status_code == second.status_code == 201
    assert first.json()["id"] != second.json()["id"]


def test_create_after_apostrophe_group_still_works(client):
    apostrophe = client.post(
        "/groups", json={"name": "Pub run", "participants": ["O'Brien", "Asha"]}
    )
    assert apostrophe.status_code == 201
    later = client.post(
        "/groups", json={"name": "Brunch", "participants": ["Dev", "Rhea"]}
    )
    assert later.status_code == 201
    assert later.json()["id"] != apostrophe.json()["id"]


def test_apostrophe_name_round_trips_unchanged(client):
    response = client.post(
        "/groups", json={"name": "Pub run", "participants": ["O'Brien", "Asha"]}
    )
    assert response.status_code == 201
    group_id = response.json()["id"]
    fetched = client.get(f"/groups/{group_id}")
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Pub run"
    assert fetched.json()["participants"] == ["O'Brien", "Asha"]


def test_missing_participants_key_is_rejected(client):
    response = client.post("/groups", json={"name": "Trip"})
    assert response.status_code == 400


def test_empty_participants_list_is_rejected(client):
    response = client.post("/groups", json={"name": "Trip", "participants": []})
    assert response.status_code == 400


def test_blank_name_is_rejected(client):
    response = client.post(
        "/groups", json={"name": "   ", "participants": ["Dev", "Rhea"]}
    )
    assert response.status_code == 400


def test_blank_participant_is_rejected(client):
    response = client.post(
        "/groups", json={"name": "Trip", "participants": ["Dev", "   ", "Rhea"]}
    )
    assert response.status_code == 400


def test_non_string_participant_is_rejected(client):
    response = client.post(
        "/groups", json={"name": "Trip", "participants": ["Dev", 7]}
    )
    assert response.status_code == 400


def test_rejected_creates_leave_no_group_behind(client):
    bad = client.post("/groups", json={"name": "Trip", "participants": []})
    assert bad.status_code == 400
    later = client.post(
        "/groups", json={"name": "Brunch", "participants": ["Dev", "Rhea"]}
    )
    assert later.status_code == 201


def test_missing_group_and_its_views_are_not_found(client):
    paths = [
        "/groups/999",
        "/groups/999/settlement",
        "/groups/999/summary",
    ]
    for path in paths:
        response = client.get(path)
        assert response.status_code == 404, path
