from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: str = ""
    llm_model: str = "qwen2.5:7b"

    host: str = "127.0.0.1"
    port: int = 7000
    auth_enabled: bool = False

    ultron_admin_user: str = "benjamin"
    ultron_admin_password: str = ""

    session_expire_hours: int = 72
    database_url: str = "sqlite:///./data/ultron.db"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
