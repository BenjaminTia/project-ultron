from fastapi import APIRouter
from pydantic import BaseModel
from services.settings_service import settings_svc

router = APIRouter(prefix="/api/settings")


class SettingsUpdate(BaseModel):
    username: str = None
    theme: str = None
    llm_base_url: str = None
    llm_api_key: str = None
    llm_model: str = None


@router.get("/")
async def get_settings():
    return settings_svc.get_all()


@router.post("/")
async def save_settings(data: SettingsUpdate):
    updates = {k: v for k, v in data.model_dump().items() if v is not None}
    settings_svc.set_many(updates)
    return {"status": "ok"}
