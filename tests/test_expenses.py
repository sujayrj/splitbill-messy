import os

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


def test_stores_an_expense(tmp_path, monkeypatch):
    monkeypatch.setenv("SPLITBILL_DB", os.path.join(tmp_path, "test.db"))
    client = TestClient(create_app())
    created = client.post("/groups", json={"name": "Trip", "participants": ["Asha", "Dev"]})
    group_id = created.json()["id"]
    response = client.post(
        f"/groups/{group_id}/expenses",
        json={"payer": "Asha", "amount": "50.00", "description": "cab"},
    )
    assert response.status_code == 201
    assert response.json()["payer"] == "Asha"


BAD_AMOUNTS = [
    "abc",
    "100",
    "100.0",
    "100.000",
    "10.5",
    "-5.00",
    "+5.00",
    "0.00",
    "₹100.00",
    "Rs 100.00",
    "1e2",
    " 100.00",
    100.0,
    None,
    True,
]

BAD_PAYERS = ["Zed", "   ", 5, None]

BAD_PARTICIPANTS = [["Zed"], [], "Dev"]


def _post_expense(client, group_id, **overrides):
    payload = {"payer": "Asha", "amount": "50.00", "description": "cab"}
    payload.update(overrides)
    return client.post(f"/groups/{group_id}/expenses", json=payload)


def test_expense_body_echoes_the_sent_fields(client, make_group):
    group_id = make_group()
    response = _post_expense(
        client, group_id, payer="Asha", amount="50.00", description="cab",
        participants=["Dev"],
    )
    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "payer": "Asha",
        "amount": "50.00",
        "description": "cab",
        "participants": ["Dev"],
    }


def test_expense_without_participants_splits_the_whole_group(client, make_group):
    group_id = make_group()
    response = _post_expense(client, group_id)
    assert response.status_code == 201
    assert response.json()["participants"] == ["Dev", "Rhea", "Asha"]


def test_expense_with_paise_echoes_the_amount_exactly(client, make_group):
    group_id = make_group()
    response = _post_expense(client, group_id, amount="100.50")
    assert response.status_code == 201
    assert response.json()["amount"] == "100.50"


@pytest.mark.parametrize("amount", BAD_AMOUNTS)
def test_rejects_a_bad_amount(client, make_group, amount):
    group_id = make_group()
    response = _post_expense(client, group_id, amount=amount)
    assert response.status_code == 400


def test_rejects_a_missing_amount_key(client, make_group):
    group_id = make_group()
    payload = {"payer": "Asha", "description": "cab"}
    response = client.post(f"/groups/{group_id}/expenses", json=payload)
    assert response.status_code == 400


@pytest.mark.parametrize("payer", BAD_PAYERS)
def test_rejects_a_bad_payer(client, make_group, payer):
    group_id = make_group()
    response = _post_expense(client, group_id, payer=payer)
    assert response.status_code == 400


@pytest.mark.parametrize("participants", BAD_PARTICIPANTS)
def test_rejects_bad_participants(client, make_group, participants):
    group_id = make_group()
    response = _post_expense(client, group_id, participants=participants)
    assert response.status_code == 400


def test_rejects_a_missing_description_key(client, make_group):
    group_id = make_group()
    payload = {"payer": "Asha", "amount": "50.00"}
    response = client.post(f"/groups/{group_id}/expenses", json=payload)
    assert response.status_code == 400


def test_posting_to_a_missing_group_is_a_404(client):
    response = _post_expense(client, 999)
    assert response.status_code == 404
