from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.db import get_group, insert_group
from app.exceptions import NotFound, SplitBillError
from app.models import group_payload

router = APIRouter()


def _clean_participants(people):
    if not isinstance(people, list) or not people:
        raise SplitBillError("participants must be a non-empty list")
    cleaned = []
    for person in people:
        if not isinstance(person, str) or not person.strip():
            raise SplitBillError("participants must be non-empty strings")
        cleaned.append(person.strip())
    return cleaned


def _clean_payload(payload):
    if not isinstance(payload, dict):
        raise SplitBillError("body must be a JSON object")
    name = payload.get("name")
    if not isinstance(name, str) or not name.strip():
        raise SplitBillError("name must be a non-empty string")
    return name.strip(), _clean_participants(payload.get("participants"))


@router.post("/groups")
def post_group(payload: dict):
    name, participants = _clean_payload(payload)
    group_id = insert_group(name, participants)
    return JSONResponse(
        status_code=201, content=group_payload(group_id, name, participants)
    )


@router.get("/groups/{group_id}")
def read_group(group_id: int):
    group = get_group(group_id)
    if group is None:
        raise NotFound("no such group")
    return JSONResponse(content=group)
