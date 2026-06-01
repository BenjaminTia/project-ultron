from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session as DBSession
from core.database import get_db, Session_ as Session, Message
from datetime import datetime, timezone
import uuid

router = APIRouter(prefix="/api/sessions")


class SessionCreate(BaseModel):
    title: str = "New Chat"
    is_agent: bool = False


class SessionUpdate(BaseModel):
    title: str


@router.get("/")
async def list_sessions(db: DBSession = Depends(get_db)):
    sessions = (
        db.query(Session)
        .order_by(Session.updated_at.desc())
        .all()
    )
    return {
        "sessions": [
            {
                "id": s.id,
                "title": s.title,
                "is_agent": s.is_agent,
                "created_at": s.created_at.isoformat(),
                "updated_at": s.updated_at.isoformat(),
            }
            for s in sessions
        ]
    }


@router.post("/")
async def create_session(req: SessionCreate, db: DBSession = Depends(get_db)):
    session = Session(
        id=str(uuid.uuid4()),
        title=req.title,
        is_agent=req.is_agent,
    )
    db.add(session)
    db.commit()
    return {
        "id": session.id,
        "title": session.title,
        "is_agent": session.is_agent,
    }


@router.get("/{session_id}")
async def get_session(session_id: str, db: DBSession = Depends(get_db)):
    session = db.query(Session).filter(Session.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    messages = (
        db.query(Message)
        .filter(Message.session_id == session_id)
        .order_by(Message.created_at.asc())
        .all()
    )

    return {
        "session": {
            "id": session.id,
            "title": session.title,
            "is_agent": session.is_agent,
        },
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "created_at": m.created_at.isoformat(),
            }
            for m in messages
        ],
    }


@router.patch("/{session_id}")
async def update_session(session_id: str, req: SessionUpdate, db: DBSession = Depends(get_db)):
    session = db.query(Session).filter(Session.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    session.title = req.title
    session.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"status": "ok"}


@router.delete("/{session_id}")
async def delete_session(session_id: str, db: DBSession = Depends(get_db)):
    db.query(Message).filter(Message.session_id == session_id).delete()
    db.query(Session).filter(Session.id == session_id).delete()
    db.commit()
    return {"status": "ok"}
