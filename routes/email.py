from fastapi import APIRouter
from pydantic import BaseModel
from services.email_service import email_svc

router = APIRouter(prefix="/api/email")


class AddAccount(BaseModel):
    name: str
    email: str
    imap_host: str
    imap_port: int = 993
    smtp_host: str
    smtp_port: int = 587
    username: str
    password: str
    use_ssl: bool = True


class SendEmail(BaseModel):
    account_id: str
    to: str
    subject: str
    body: str


class DraftReply(BaseModel):
    account_id: str
    message_id: str
    context: str = ""


class FetchRequest(BaseModel):
    account_id: str
    folder: str = "INBOX"
    limit: int = 50


@router.get("/accounts")
async def list_accounts():
    accounts = await email_svc.list_accounts()
    return {"accounts": accounts}


@router.post("/accounts")
async def add_account(data: AddAccount):
    acc_id = await email_svc.add_account(
        data.name, data.email,
        data.imap_host, data.imap_port,
        data.smtp_host, data.smtp_port,
        data.username, data.password,
        data.use_ssl,
    )
    return {"id": acc_id}


@router.delete("/accounts/{account_id}")
async def delete_account(account_id: str):
    await email_svc.delete_account(account_id)
    return {"status": "ok"}


@router.post("/fetch")
async def fetch_messages(data: FetchRequest):
    result = await email_svc.fetch_messages(data.account_id, data.folder, data.limit)
    return result


@router.get("/messages")
async def get_messages(account_id: str, folder: str = "INBOX", limit: int = 50):
    msgs = await email_svc.get_cached_messages(account_id, folder, limit)
    return {"messages": msgs}


@router.post("/send")
async def send_email(data: SendEmail):
    result = await email_svc.send_email(data.account_id, data.to, data.subject, data.body)
    return result


@router.post("/draft")
async def draft_reply(data: DraftReply):
    draft = await email_svc.draft_reply(data.account_id, data.message_id, data.context)
    return {"draft": draft}
