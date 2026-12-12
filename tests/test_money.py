"""Unit tests for the money helpers and the settlement engine."""

import pytest

from app.currency_utils import money, to_paise
from app.exceptions import SplitBillError
from app.settlement_engine import balances_for, settle, split_paise


@pytest.mark.parametrize(
    "value, expected",
    [
        ("100.00", 10000),
        ("0.50", 50),
        ("0.01", 1),
        ("1000.00", 100000),
    ],
)
def test_to_paise_valid_amounts(value, expected):
    assert to_paise(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "abc",
        "",
        "100",
        "100.0",
        "100.000",
        "10.5",
        "-5.00",
        "+5.00",
        "₹100.00",
        "1e2",
        100.0,
        None,
        True,
    ],
)
def test_to_paise_rejects_bad_amounts(value):
    with pytest.raises(SplitBillError):
        to_paise(value)


@pytest.mark.parametrize(
    "paise, expected",
    [
        (10000, "100.00"),
        (3434, "34.34"),
        (5, "0.05"),
        (0, "0.00"),
    ],
)
def test_money_renders_paise(paise, expected):
    assert money(paise) == expected


def test_money_round_trips_to_paise():
    assert money(to_paise("34.34")) == "34.34"


@pytest.mark.parametrize(
    "total, participants, payer, expected",
    [
        (10000, ["Dev", "Rhea", "Asha"], "Asha", [3400, 3300, 3300]),
        (10300, ["A", "B", "C"], "A", [3500, 3400, 3400]),
        (10050, ["Dev", "Rhea", "Asha"], "Asha", [3400, 3300, 3350]),
        (10000, ["Dev", "Dev", "Rhea"], "Asha", [3400, 3300, 3300]),
    ],
)
def test_split_paise_examples(total, participants, payer, expected):
    assert split_paise(total, participants, payer) == expected


def test_split_paise_always_sums_to_the_total():
    shares = split_paise(10050, ["Dev", "Rhea"], "Asha")
    assert sum(shares) == 10050


def test_balances_for_nets_to_zero():
    expenses = [
        {
            "payer": "Asha",
            "amount": "100.00",
            "participants": ["Dev", "Rhea", "Asha"],
        },
        {"payer": "Dev", "amount": "50.00", "participants": ["Dev", "Asha"]},
    ]
    balances = balances_for(expenses, ["Dev", "Rhea", "Asha"])
    assert sum(balances.values()) == 0


def test_settle_clears_two_creditors_in_roster_order():
    expenses = [
        {"payer": "Dev", "amount": "50.00", "participants": ["Rhea"]},
        {"payer": "Asha", "amount": "50.00", "participants": ["Rhea"]},
    ]
    assert settle(expenses, ["Dev", "Rhea", "Asha"]) == [
        {"from": "Rhea", "to": "Dev", "amount": "50.00"},
        {"from": "Rhea", "to": "Asha", "amount": "50.00"},
    ]


def test_settle_of_a_self_only_expense_is_empty():
    expenses = [{"payer": "Dev", "amount": "25.00", "participants": ["Dev"]}]
    assert settle(expenses, ["Dev", "Rhea", "Asha"]) == []
