from fastapi import APIRouter, Depends
from pydantic import BaseModel
from src.llm_core import llm, LLMClient
from sqlalchemy.orm import Session as DBSession
from core.database import get_db, LLMProvider

router = APIRouter(prefix="/api/agents")


@router.get("/config")
async def get_config():
    from core.config import settings
    return {
        "base_url": settings.llm_base_url,
        "model": settings.llm_model,
        "connected": await llm.check(),
    }


@router.get("/models")
async def list_models(db: DBSession = Depends(get_db)):
    providers = db.query(LLMProvider).filter(LLMProvider.enabled == True).all()
    result = []
    for p in providers:
        client = LLMClient.from_provider_row(p)
        models = await client.list_models()
        if models:
            result.append({
                "provider_id": p.id,
                "provider_name": p.name,
                "models": models,
            })
    return {"providers": result}


@router.get("/tools")
async def list_tools():
    from src.agent_tools import TOOLS
    return {"tools": [t["function"]["name"] for t in TOOLS]}
