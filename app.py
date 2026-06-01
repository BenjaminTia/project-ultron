import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from pydantic import BaseModel
from core.database import init_db
from core.auth import auth
from core.config import settings
from routes.chat import router as chat_router
from routes.sessions import router as sessions_router
from routes.agents import router as agents_router
from routes.settings import router as settings_router
from routes.calendar import router as calendar_router
from routes.email import router as email_router
from routes.upload import router as upload_router
from routes.providers import router as providers_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    print(f"\n  +{'-'*41}+")
    print(f"  |       Project Ultron  v1.0             |")
    print(f"  |     Your personal AI workspace         |")
    print(f"  +{'-'*41}+")
    print(f"  -> http://{settings.host}:{settings.port}")
    print(f"  -> LLM: {settings.llm_base_url} / {settings.llm_model}\n")
    yield


app = FastAPI(title="Project Ultron", version="1.0.0", lifespan=lifespan)
app.middleware("http")(auth)

app.include_router(chat_router)
app.include_router(sessions_router)
app.include_router(agents_router)
app.include_router(settings_router)
app.include_router(calendar_router)
app.include_router(email_router)
app.include_router(upload_router)
app.include_router(providers_router)

static_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")

uploads_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "uploads")
os.makedirs(uploads_dir, exist_ok=True)
app.mount("/api/files", StaticFiles(directory=uploads_dir), name="uploads")


@app.get("/")
async def root():
    return FileResponse(os.path.join(static_dir, "index.html"))


@app.get("/api/info")
async def info():
    from services.settings_service import settings_svc
    name = settings_svc.get("username") or "Benjamin"
    return {
        "name": "Project Ultron",
        "version": "1.0.0",
        "owner": name,
    }


class WebSearchRequest(BaseModel):
    query: str


@app.post("/api/web-search")
async def web_search(req: WebSearchRequest):
    from src.agent_tools import _web_search
    result = await _web_search(req.query)
    return {"query": req.query, "results": result}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host=settings.host, port=settings.port, reload=True)
