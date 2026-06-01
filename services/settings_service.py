from core.database import SessionLocal, Setting


class SettingsService:
    DEFAULTS = {
        "username": "Benjamin",
        "theme": "dark",
        "llm_base_url": "http://localhost:11434/v1",
        "llm_api_key": "",
        "llm_model": "qwen2.5:7b",
    }

    def get(self, key: str) -> str:
        db = SessionLocal()
        try:
            row = db.query(Setting).filter(Setting.key == key).first()
            if row:
                return row.value
            return self.DEFAULTS.get(key, "")
        finally:
            db.close()

    def set(self, key: str, value: str):
        db = SessionLocal()
        try:
            row = db.query(Setting).filter(Setting.key == key).first()
            if row:
                row.value = value
            else:
                db.add(Setting(key=key, value=value))
            db.commit()
        finally:
            db.close()

    def get_all(self) -> dict:
        db = SessionLocal()
        try:
            rows = db.query(Setting).all()
            result = dict(self.DEFAULTS)
            for r in rows:
                result[r.key] = r.value
            return result
        finally:
            db.close()

    def set_many(self, data: dict):
        db = SessionLocal()
        try:
            for key, value in data.items():
                if value is None:
                    value = ""
                row = db.query(Setting).filter(Setting.key == key).first()
                if row:
                    row.value = str(value)
                else:
                    db.add(Setting(key=key, value=str(value)))
            db.commit()
        finally:
            db.close()


settings_svc = SettingsService()
