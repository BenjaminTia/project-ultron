from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session as DBSession
from core.database import get_db, LLMProvider
from typing import Optional
import uuid

router = APIRouter(prefix="/api/providers")


class ProviderCreate(BaseModel):
    name: str
    base_url: str
    api_key: str = ""
    model: str = ""
    enabled: bool = True


class ProviderUpdate(BaseModel):
    name: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    model: Optional[str] = None
    enabled: Optional[bool] = None


@router.get("/")
async def list_providers(db: DBSession = Depends(get_db)):
    providers = db.query(LLMProvider).order_by(LLMProvider.name).all()
    return {
        "providers": [
            {
                "id": p.id,
                "name": p.name,
                "base_url": p.base_url,
                "api_key": p.api_key,
                "model": p.model,
                "enabled": p.enabled,
            }
            for p in providers
        ]
    }


@router.post("/")
async def create_provider(req: ProviderCreate, db: DBSession = Depends(get_db)):
    provider = LLMProvider(
        id=str(uuid.uuid4()),
        name=req.name,
        base_url=req.base_url,
        api_key=req.api_key,
        model=req.model,
        enabled=req.enabled,
    )
    db.add(provider)
    db.commit()
    return {
        "id": provider.id,
        "name": provider.name,
        "base_url": provider.base_url,
        "api_key": provider.api_key,
        "model": provider.model,
        "enabled": provider.enabled,
    }


@router.put("/{provider_id}")
async def update_provider(provider_id: str, req: ProviderUpdate, db: DBSession = Depends(get_db)):
    p = db.query(LLMProvider).filter(LLMProvider.id == provider_id).first()
    if not p:
        raise HTTPException(404, "Provider not found")
    if req.name is not None:
        p.name = req.name
    if req.base_url is not None:
        p.base_url = req.base_url
    if req.api_key is not None:
        p.api_key = req.api_key
    if req.model is not None:
        p.model = req.model
    if req.enabled is not None:
        p.enabled = req.enabled
    db.commit()
    return {
        "id": p.id,
        "name": p.name,
        "base_url": p.base_url,
        "api_key": p.api_key,
        "model": p.model,
        "enabled": p.enabled,
    }


@router.delete("/{provider_id}")
async def delete_provider(provider_id: str, db: DBSession = Depends(get_db)):
    p = db.query(LLMProvider).filter(LLMProvider.id == provider_id).first()
    if not p:
        raise HTTPException(404, "Provider not found")
    db.delete(p)
    db.commit()
    return {"status": "ok"}


@router.put("/{provider_id}/toggle")
async def toggle_provider(provider_id: str, db: DBSession = Depends(get_db)):
    p = db.query(LLMProvider).filter(LLMProvider.id == provider_id).first()
    if not p:
        raise HTTPException(404, "Provider not found")
    p.enabled = not p.enabled
    db.commit()
    return {"id": p.id, "enabled": p.enabled}
