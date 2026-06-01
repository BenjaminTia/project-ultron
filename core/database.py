from sqlalchemy import create_engine, Column, String, Text, DateTime, Boolean, JSON, Integer
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from datetime import datetime, timezone
import uuid

from core.config import settings

engine = create_engine(settings.database_url, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


class Setting(Base):
    __tablename__ = "settings"

    key = Column(String, primary_key=True)
    value = Column(Text)


class Session_(Base):
    __tablename__ = "sessions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, default="New Chat")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    is_agent = Column(Boolean, default=False)


class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String, index=True)
    role = Column(String)
    content = Column(Text)
    metadata_ = Column("metadata", JSON, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Memory(Base):
    __tablename__ = "memories"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    key = Column(String, unique=True, index=True)
    content = Column(Text)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class EmailAccount(Base):
    __tablename__ = "email_accounts"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String)
    email = Column(String)
    imap_host = Column(String)
    imap_port = Column(Integer, default=993)
    smtp_host = Column(String)
    smtp_port = Column(Integer, default=587)
    username = Column(String)
    password = Column(String)
    use_ssl = Column(Boolean, default=True)


class EmailMessage_(Base):
    __tablename__ = "email_messages"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    account_id = Column(String, index=True)
    uid = Column(String)
    subject = Column(String)
    sender = Column(String)
    recipients = Column(String)
    body = Column(Text)
    is_read = Column(Boolean, default=False)
    folder = Column(String, default="INBOX")
    received_at = Column(DateTime)


class CalendarAccount(Base):
    __tablename__ = "calendar_accounts"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String)
    caldav_url = Column(String)
    username = Column(String)
    password = Column(String)
    color = Column(String, default="#6c5ce7")


class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    account_id = Column(String, index=True)
    cal_uid = Column(String)
    title = Column(String)
    description = Column(Text, nullable=True)
    location = Column(String, nullable=True)
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    is_all_day = Column(Boolean, default=False)


class LLMProvider(Base):
    __tablename__ = "llm_providers"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    base_url = Column(String, nullable=False)
    api_key = Column(String, default="")
    model = Column(String, default="")
    enabled = Column(Boolean, default=True)


def init_db():
    Base.metadata.create_all(bind=engine)
    # Seed default provider from legacy settings if no providers exist
    from sqlalchemy.orm import Session
    session = SessionLocal()
    try:
        count = session.query(LLMProvider).count()
        if count == 0:
            from services.settings_service import settings_svc
            url = settings_svc.get("llm_base_url") or "http://localhost:11434/v1"
            key = settings_svc.get("llm_api_key") or ""
            model = settings_svc.get("llm_model") or ""
            session.add(LLMProvider(
                id=str(uuid.uuid4()),
                name="Default Provider",
                base_url=url,
                api_key=key,
                model=model,
                enabled=True,
            ))
            session.commit()
    finally:
        session.close()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
