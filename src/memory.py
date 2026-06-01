from core.database import Memory, SessionLocal


class MemoryService:
    async def store(self, key: str, content: str):
        db = SessionLocal()
        try:
            existing = db.query(Memory).filter(Memory.key == key).first()
            if existing:
                existing.content = content
            else:
                db.add(Memory(key=key, content=content))
            db.commit()
        finally:
            db.close()

    async def search(self, query: str) -> list[str]:
        db = SessionLocal()
        try:
            results = db.query(Memory).all()
            if not results:
                return []
            query_lower = query.lower()
            scored = []
            for m in results:
                score = 0
                words = query_lower.split()
                for w in words:
                    if w in m.key.lower():
                        score += 3
                    if w in m.content.lower():
                        score += 1
                if score > 0:
                    scored.append((score, m.content))
            scored.sort(key=lambda x: -x[0])
            return [s[1] for s in scored[:5]]
        finally:
            db.close()

    async def list_all(self) -> list[dict]:
        db = SessionLocal()
        try:
            results = db.query(Memory).all()
            return [{"key": m.key, "content": m.content} for m in results]
        finally:
            db.close()

    async def delete(self, key: str):
        db = SessionLocal()
        try:
            db.query(Memory).filter(Memory.key == key).delete()
            db.commit()
        finally:
            db.close()
