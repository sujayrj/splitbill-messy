"""API-level tests for the settlement endpoint."""


def _post_expense(client, group_id, payer, amount, description, participants=None):
    payload = {"payer": payer, "amount": amount, "description": description}
    if participants is not None:
        payload["participants"] = participants
    response = client.post(f"/groups/{group_id}/expenses", json=payload)
    assert response.status_code == 201


def _settlement(client, group_id):
    response = client.get(f"/groups/{group_id}/settlement")
    assert response.status_code == 200
    return response.json()


def test_spec_example_omitted_participants(client, make_group):
    group_id = make_group()
    _post_expense(client, group_id, "Asha", "100.00", "dinner")
    assert _settlement(client, group_id) == {
        "transfers": [
            {"from": "Dev", "to": "Asha", "amount": "34.00"},
            {"from": "Rhea", "to": "Asha", "amount": "33.00"},
        ]
    }


def test_omitted_participants_match_explicit_roster(client, make_group):
    implicit_id = make_group()
    explicit_id = make_group(name="Twin")
    _post_expense(client, implicit_id, "Asha", "100.00", "dinner")
    _post_expense(
        client, explicit_id, "Asha", "100.00", "dinner", ["Dev", "Rhea", "Asha"]
    )
    assert _settlement(client, implicit_id) == _settlement(client, explicit_id)


def test_explicit_subset_splits_evenly(client, make_group):
    group_id = make_group()
    _post_expense(client, group_id, "Asha", "100.00", "dinner", ["Dev", "Rhea"])
    assert _settlement(client, group_id) == {
        "transfers": [
            {"from": "Dev", "to": "Asha", "amount": "50.00"},
            {"from": "Rhea", "to": "Asha", "amount": "50.00"},
        ]
    }


def test_paying_only_for_yourself_needs_no_transfer(client, make_group):
    group_id = make_group()
    _post_expense(client, group_id, "Dev", "25.00", "solo", ["Dev"])
    assert _settlement(client, group_id) == {"transfers": []}


def test_leftover_rupee_goes_to_earlier_name(client, make_group):
    group_id = make_group(participants=["Asha", "Dev", "Rhea"])
    _post_expense(client, group_id, "Asha", "100.00", "dinner", ["Asha", "Dev", "Rhea"])
    assert _settlement(client, group_id) == {
        "transfers": [
            {"from": "Dev", "to": "Asha", "amount": "33.00"},
            {"from": "Rhea", "to": "Asha", "amount": "33.00"},
        ]
    }


def test_duplicate_participants_count_extra_shares(client, make_group):
    group_id = make_group()
    _post_expense(client, group_id, "Asha", "100.00", "dinner", ["Dev", "Dev", "Rhea"])
    assert _settlement(client, group_id) == {
        "transfers": [
            {"from": "Dev", "to": "Asha", "amount": "67.00"},
            {"from": "Rhea", "to": "Asha", "amount": "33.00"},
        ]
    }


def test_leftover_paise_rides_on_the_payer(client, make_group):
    group_id = make_group()
    _post_expense(client, group_id, "Asha", "100.50", "dinner")
    transfers = _settlement(client, group_id)["transfers"]
    assert transfers == [
        {"from": "Dev", "to": "Asha", "amount": "34.00"},
        {"from": "Rhea", "to": "Asha", "amount": "33.00"},
    ]
    transferred_paise = sum(
        int(transfer["amount"].replace(".", "")) for transfer in transfers
    )
    assert transferred_paise == 6700


def test_settlement_nets_every_expense(client, make_group):
    group_id = make_group()
    _post_expense(client, group_id, "Asha", "100.00", "dinner")
    _post_expense(client, group_id, "Asha", "50.00", "dessert")
    _post_expense(client, group_id, "Dev", "25.00", "coffee", ["Dev"])
    assert _settlement(client, group_id) == {
        "transfers": [
            {"from": "Dev", "to": "Asha", "amount": "51.00"},
            {"from": "Rhea", "to": "Asha", "amount": "50.00"},
        ]
    }


def test_two_creditors_settle_in_roster_order(client, make_group):
    group_id = make_group()
    _post_expense(client, group_id, "Dev", "50.00", "taxi", ["Rhea"])
    _post_expense(client, group_id, "Asha", "50.00", "tickets", ["Rhea"])
    assert _settlement(client, group_id) == {
        "transfers": [
            {"from": "Rhea", "to": "Dev", "amount": "50.00"},
            {"from": "Rhea", "to": "Asha", "amount": "50.00"},
        ]
    }


def test_two_debtors_pay_in_roster_order(client, make_group):
    group_id = make_group()
    _post_expense(client, group_id, "Rhea", "100.00", "hotel")
    assert _settlement(client, group_id) == {
        "transfers": [
            {"from": "Dev", "to": "Rhea", "amount": "34.00"},
            {"from": "Asha", "to": "Rhea", "amount": "33.00"},
        ]
    }


def test_group_with_no_expenses_settles_empty(client, make_group):
    group_id = make_group()
    assert _settlement(client, group_id) == {"transfers": []}


def test_summary_before_and_after_expense(client, make_group):
    group_id = make_group(name="Trip")
    assert client.get(f"/groups/{group_id}/summary").json() == {
        "summary": "Trip is settled"
    }
    _post_expense(client, group_id, "Asha", "100.00", "dinner")
    summary = client.get(f"/groups/{group_id}/summary").json()["summary"]
    assert "Dev pays Asha" in summary
    assert "34.00" in summary
