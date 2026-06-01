from fastapi import APIRouter
from pydantic import BaseModel
from services.calendar_service import calendar_svc

router = APIRouter(prefix="/api/calendar")


class AddAccount(BaseModel):
    name: str
    caldav_url: str
    username: str
    password: str
    color: str = "#6c5ce7"


class SyncRequest(BaseModel):
    account_id: str


@router.get("/accounts")
async def list_accounts():
    accounts = await calendar_svc.list_accounts()
    return {"accounts": accounts}


@router.post("/accounts")
async def add_account(data: AddAccount):
    acc_id = await calendar_svc.add_account(data.name, data.caldav_url, data.username, data.password, data.color)
    return {"id": acc_id}


@router.delete("/accounts/{account_id}")
async def delete_account(account_id: str):
    await calendar_svc.delete_account(account_id)
    return {"status": "ok"}


@router.post("/sync")
async def sync(data: SyncRequest):
    result = await calendar_svc.sync(data.account_id)
    return result


@router.get("/events")
async def get_events(account_id: str = None, days: int = 30):
    events = await calendar_svc.get_events(account_id, days)
    return {"events": events}
