from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.currency_utils import money, to_paise
from app.db import get_group, insert_expense, list_expenses
from app.exceptions import NotFound, SplitBillError
from app.models import expense_payload
from app.notifications import format_summary
from app.settlement_engine import settle

router = APIRouter()


def _clean_participants(chosen, members):
    if chosen is None:
        return list(members)
    if not isinstance(chosen, list) or not chosen:
        raise SplitBillError("participants must be a non-empty list")
    cleaned = []
    for person in chosen:
        if not isinstance(person, str) or person.strip() not in members:
            raise SplitBillError("participants must be group members")
        cleaned.append(person.strip())
    return cleaned


def _clean_expense(payload, members):
    if not isinstance(payload, dict):
        raise SplitBillError("body must be a JSON object")
    payer = payload.get("payer")
    if not isinstance(payer, str) or not payer.strip():
        raise SplitBillError("payer must be a non-empty string")
    payer = payer.strip()
    if payer not in members:
        raise SplitBillError("payer must be a group member")
    amount = to_paise(payload.get("amount"))
    if amount <= 0:
        raise SplitBillError("amount must be greater than zero")
    description = payload.get("description")
    if not isinstance(description, str):
        raise SplitBillError("description must be a string")
    participants = _clean_participants(payload.get("participants"), members)
    return payer, money(amount), description.strip(), participants


@router.post("/groups/{group_id}/expenses")
def post_expense(group_id: int, payload: dict):
    group = get_group(group_id)
    if group is None:
        raise NotFound("no such group")
    payer, amount, description, participants = _clean_expense(
        payload, group["participants"]
    )
    expense_id = insert_expense(group_id, payer, amount, description, participants)
    return JSONResponse(
        status_code=201,
        content=expense_payload(expense_id, payer, amount, description, participants),
    )


@router.get("/groups/{group_id}/settlement")
def read_settlement(group_id: int):
    group = get_group(group_id)
    if group is None:
        raise NotFound("no such group")
    transfers = settle(list_expenses(group_id), group["participants"])
    return JSONResponse(content={"transfers": transfers})


@router.get("/groups/{group_id}/summary")
def read_summary(group_id: int):
    group = get_group(group_id)
    if group is None:
        raise NotFound("no such group")
    transfers = settle(list_expenses(group_id), group["participants"])
    return JSONResponse(content={"summary": format_summary(group["name"], transfers)})
