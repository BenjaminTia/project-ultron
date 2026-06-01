from core.config import settings
from services.settings_service import settings_svc
from core.database import LLMProvider, SessionLocal
import httpx
import json


class LLMClient:
    def __init__(self, base_url: str = None, api_key: str = "", model: str = ""):
        self.base_url = (base_url or settings.llm_base_url).rstrip("/")
        self.api_key = api_key or settings.llm_api_key
        self.model = model or settings.llm_model
        self.headers = {"Content-Type": "application/json"}
        if self.api_key:
            self.headers["Authorization"] = f"Bearer {self.api_key}"

    @staticmethod
    def from_provider_id(provider_id: str):
        db = SessionLocal()
        try:
            p = db.query(LLMProvider).filter(LLMProvider.id == provider_id).first()
            if not p:
                return LLMClient()
            return LLMClient(base_url=p.base_url, api_key=p.api_key, model=p.model)
        finally:
            db.close()

    @staticmethod
    def from_provider_row(p):
        return LLMClient(base_url=p.base_url, api_key=p.api_key, model=p.model)

    async def chat(self, messages, tools=None, stream=False, temperature=0.7, model=None):
        payload = {
            "model": model or self.model,
            "messages": messages,
            "stream": stream,
            "temperature": temperature,
        }
        if tools:
            payload["tools"] = tools

        async with httpx.AsyncClient(timeout=180.0) as client:
            if stream:
                return await self._stream_chat(client, payload)
            resp = await client.post(
                f"{self.base_url}/chat/completions",
                headers=self.headers,
                json=payload,
            )
            resp.raise_for_status()
            return resp.json()

    async def _stream_chat(self, client, payload):
        async with client.stream(
            "POST",
            f"{self.base_url}/chat/completions",
            headers=self.headers,
            json=payload,
        ) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if line.startswith("data: "):
                    data = line[6:].strip()
                    if data == "[DONE]":
                        break
                    if data:
                        yield json.loads(data)

    async def check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(
                    f"{self.base_url}/models",
                    headers=self.headers,
                )
                return resp.status_code < 500
        except Exception:
            return False

    async def list_models(self) -> list[str]:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"{self.base_url}/models",
                    headers=self.headers,
                )
                resp.raise_for_status()
                data = resp.json()
                models = []
                for m in data.get("data", []):
                    mid = m.get("id") or m.get("model") or ""
                    if mid:
                        models.append(mid)
                return models
        except Exception:
            return []


llm = LLMClient()
