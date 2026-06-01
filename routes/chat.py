from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session as DBSession
from core.database import get_db, Message
from src.chat_processor import process_chat
from src.memory import MemoryService
from src.llm_core import llm
from typing import Optional

router = APIRouter(prefix="/api")
memory_service = MemoryService()


class ChatRequest(BaseModel):
    session_id: str
    message: str
    is_agent: bool = False
    model: Optional[str] = None
    provider_id: Optional[str] = None
    files: Optional[list[dict]] = None


@router.post("/chat")
async def chat(request: ChatRequest, db: DBSession = Depends(get_db)):
    history = (
        db.query(Message)
        .filter(Message.session_id == request.session_id)
        .order_by(Message.created_at.asc())
        .all()
    )

    result = await process_chat(
        session_id=request.session_id,
        message=request.message,
        history=history,
        is_agent=request.is_agent,
        db=db,
        memory_service=memory_service,
        model=request.model,
        provider_id=request.provider_id,
        files=request.files,
    )

    return result


@router.get("/health")
async def health():
    llm_ok = await llm.check()
    return {"status": "ok", "llm_connected": llm_ok, "version": "1.0.0"}


@router.get("/memories")
async def list_memories():
    items = await memory_service.list_all()
    return {"memories": items}


class MemoryStore(BaseModel):
    key: str
    content: str


@router.post("/memories")
async def store_memory(req: MemoryStore):
    await memory_service.store(req.key, req.content)
    return {"status": "ok"}


@router.delete("/memories/{key}")
async def delete_memory(key: str):
    await memory_service.delete(key)
    return {"status": "ok"}
