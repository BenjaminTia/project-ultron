from core.database import SessionLocal, CalendarAccount, CalendarEvent
from datetime import datetime, timezone, timedelta
import caldav
import icalendar
import uuid
import re


class CalendarService:
    async def list_accounts(self) -> list[dict]:
        db = SessionLocal()
        try:
            accounts = db.query(CalendarAccount).all()
            return [
                {
                    "id": a.id,
                    "name": a.name,
                    "caldav_url": a.caldav_url,
                    "username": a.username,
                    "color": a.color,
                }
                for a in accounts
            ]
        finally:
            db.close()

    async def add_account(self, name: str, caldav_url: str, username: str, password: str, color: str = "#6c5ce7"):
        db = SessionLocal()
        try:
            acc = CalendarAccount(
                id=str(uuid.uuid4()),
                name=name,
                caldav_url=caldav_url,
                username=username,
                password=password,
                color=color,
            )
            db.add(acc)
            db.commit()
            return acc.id
        finally:
            db.close()

    async def delete_account(self, account_id: str):
        db = SessionLocal()
        try:
            db.query(CalendarEvent).filter(CalendarEvent.account_id == account_id).delete()
            db.query(CalendarAccount).filter(CalendarAccount.id == account_id).delete()
            db.commit()
        finally:
            db.close()

    async def sync(self, account_id: str):
        db = SessionLocal()
        try:
            acc = db.query(CalendarAccount).filter(CalendarAccount.id == account_id).first()
            if not acc:
                return {"error": "Account not found"}

            client = caldav.DAVClient(
                url=acc.caldav_url,
                username=acc.username,
                password=acc.password,
            )
            principal = client.principal()
            calendars = principal.calendars()

            synced = 0
            now = datetime.now(timezone.utc)

            for cal in calendars:
                results = cal.date_search(
                    start=now - timedelta(days=365),
                    end=now + timedelta(days=365),
                )

                for event_data in results:
                    cal_data = event_data.data
                    if isinstance(cal_data, bytes):
                        cal_data = cal_data.decode("utf-8")

                    cal_obj = icalendar.Calendar.from_ical(cal_data)
                    for component in cal_obj.walk():
                        if component.name == "VEVENT":
                            uid_val = str(component.get("UID", str(uuid.uuid4())))
                            existing = db.query(CalendarEvent).filter(
                                CalendarEvent.account_id == account_id,
                                CalendarEvent.cal_uid == uid_val,
                            ).first()

                            dtstart = component.get("DTSTART")
                            dtend = component.get("DTEND") or component.get("DTSTART")

                            start = self._parse_dt(dtstart)
                            end = self._parse_dt(dtend)

                            if existing:
                                existing.title = str(component.get("SUMMARY", "Untitled"))
                                existing.description = str(component.get("DESCRIPTION", ""))
                                existing.location = str(component.get("LOCATION", ""))
                                existing.start_time = start
                                existing.end_time = end
                            else:
                                db.add(CalendarEvent(
                                    id=str(uuid.uuid4()),
                                    account_id=account_id,
                                    cal_uid=uid_val,
                                    title=str(component.get("SUMMARY", "Untitled")),
                                    description=str(component.get("DESCRIPTION", "")),
                                    location=str(component.get("LOCATION", "")),
                                    start_time=start,
                                    end_time=end,
                                    is_all_day=dtstart and not hasattr(dtstart, "dt"),
                                ))
                            synced += 1

            db.commit()
            return {"synced": synced}
        except Exception as e:
            return {"error": str(e)}
        finally:
            db.close()

    async def get_events(self, account_id: str = None, days: int = 30) -> list[dict]:
        db = SessionLocal()
        try:
            now = datetime.now(timezone.utc)
            end = now + timedelta(days=days)
            q = db.query(CalendarEvent).filter(
                CalendarEvent.start_time >= now - timedelta(days=1),
                CalendarEvent.start_time <= end,
            )
            if account_id:
                q = q.filter(CalendarEvent.account_id == account_id)
            events = q.order_by(CalendarEvent.start_time.asc()).all()
            return [
                {
                    "id": e.id,
                    "account_id": e.account_id,
                    "title": e.title,
                    "description": e.description,
                    "location": e.location,
                    "start": e.start_time.isoformat() if e.start_time else None,
                    "end": e.end_time.isoformat() if e.end_time else None,
                    "is_all_day": e.is_all_day,
                }
                for e in events
            ]
        finally:
            db.close()

    def _parse_dt(self, dt_val):
        if dt_val is None:
            return None
        dt = dt_val.dt
        if isinstance(dt, datetime):
            return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt
        from datetime import date
        if isinstance(dt, date):
            return datetime(dt.year, dt.month, dt.day, tzinfo=timezone.utc)
        return dt


calendar_svc = CalendarService()
