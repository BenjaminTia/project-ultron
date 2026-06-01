from core.database import SessionLocal, EmailAccount, EmailMessage_
import imaplib
import smtplib
import email as email_lib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timezone
import uuid
import asyncio


class EmailService:
    async def list_accounts(self) -> list[dict]:
        db = SessionLocal()
        try:
            accounts = db.query(EmailAccount).all()
            return [
                {
                    "id": a.id,
                    "name": a.name,
                    "email": a.email,
                    "imap_host": a.imap_host,
                    "imap_port": a.imap_port,
                    "smtp_host": a.smtp_host,
                    "smtp_port": a.smtp_port,
                    "username": a.username,
                }
                for a in accounts
            ]
        finally:
            db.close()

    async def add_account(self, name: str, email: str, imap_host: str, imap_port: int,
                          smtp_host: str, smtp_port: int, username: str, password: str, use_ssl: bool = True):
        db = SessionLocal()
        try:
            acc = EmailAccount(
                id=str(uuid.uuid4()),
                name=name, email=email,
                imap_host=imap_host, imap_port=imap_port,
                smtp_host=smtp_host, smtp_port=smtp_port,
                username=username, password=password,
                use_ssl=use_ssl,
            )
            db.add(acc)
            db.commit()
            return acc.id
        finally:
            db.close()

    async def delete_account(self, account_id: str):
        db = SessionLocal()
        try:
            db.query(EmailMessage_).filter(EmailMessage_.account_id == account_id).delete()
            db.query(EmailAccount).filter(EmailAccount.id == account_id).delete()
            db.commit()
        finally:
            db.close()

    async def fetch_messages(self, account_id: str, folder: str = "INBOX", limit: int = 50):
        db = SessionLocal()
        try:
            acc = db.query(EmailAccount).filter(EmailAccount.id == account_id).first()
            if not acc:
                return {"error": "Account not found"}

            def _fetch():
                if acc.use_ssl:
                    mail = imaplib.IMAP4_SSL(acc.imap_host, acc.imap_port)
                else:
                    mail = imaplib.IMAP4(acc.imap_host, acc.imap_port)
                mail.login(acc.username, acc.password)
                mail.select(folder)

                _, data = mail.search(None, "ALL")
                uids = data[0].split()[-limit:] if data[0] else []

                messages = []
                for uid in uids:
                    _, msg_data = mail.fetch(uid, "(RFC822)")
                    raw = msg_data[0][1]
                    msg = email_lib.message_from_bytes(raw)

                    body = ""
                    if msg.is_multipart():
                        for part in msg.walk():
                            if part.get_content_type() == "text/plain":
                                body = part.get_payload(decode=True).decode("utf-8", errors="replace")
                                break
                    else:
                        body = msg.get_payload(decode=True).decode("utf-8", errors="replace")

                    subject = str(msg.get("Subject", "(No Subject)"))
                    sender = str(msg.get("From", ""))
                    recipients = str(msg.get("To", ""))
                    date_str = str(msg.get("Date", ""))

                    msg_id = str(uuid.uuid4())
                    existing = db.query(EmailMessage_).filter(
                        EmailMessage_.account_id == account_id,
                        EmailMessage_.uid == str(uid),
                    ).first()

                    if not existing:
                        db.add(EmailMessage_(
                            id=msg_id,
                            account_id=account_id,
                            uid=str(uid),
                            subject=subject,
                            sender=sender,
                            recipients=recipients,
                            body=body,
                            folder=folder,
                            received_at=datetime.now(timezone.utc),
                        ))

                    messages.append({
                        "id": msg_id if not existing else existing.id,
                        "subject": subject,
                        "sender": sender,
                        "recipients": recipients,
                        "body": body[:500],
                        "is_read": existing.is_read if existing else False,
                    })

                db.commit()
                mail.logout()
                return messages

            return await asyncio.to_thread(_fetch)
        finally:
            db.close()

    async def get_cached_messages(self, account_id: str, folder: str = "INBOX", limit: int = 50):
        db = SessionLocal()
        try:
            msgs = (
                db.query(EmailMessage_)
                .filter(EmailMessage_.account_id == account_id, EmailMessage_.folder == folder)
                .order_by(EmailMessage_.received_at.desc())
                .limit(limit)
                .all()
            )
            return [
                {
                    "id": m.id,
                    "subject": m.subject,
                    "sender": m.sender,
                    "recipients": m.recipients,
                    "body": m.body[:500] if m.body else "",
                    "is_read": m.is_read,
                    "received_at": m.received_at.isoformat() if m.received_at else None,
                }
                for m in msgs
            ]
        finally:
            db.close()

    async def send_email(self, account_id: str, to: str, subject: str, body: str):
        db = SessionLocal()
        try:
            acc = db.query(EmailAccount).filter(EmailAccount.id == account_id).first()
            if not acc:
                return {"error": "Account not found"}

            def _send():
                msg = MIMEMultipart()
                msg["From"] = acc.email
                msg["To"] = to
                msg["Subject"] = subject
                msg.attach(MIMEText(body, "plain"))

                if acc.smtp_port == 465:
                    server = smtplib.SMTP_SSL(acc.smtp_host, acc.smtp_port)
                else:
                    server = smtplib.SMTP(acc.smtp_host, acc.smtp_port)
                    server.starttls()

                server.login(acc.username, acc.password)
                server.send_message(msg)
                server.quit()

            await asyncio.to_thread(_send)
            return {"status": "sent", "to": to, "subject": subject}
        except Exception as e:
            return {"error": str(e)}
        finally:
            db.close()

    async def draft_reply(self, account_id: str, message_id: str, context: str = "") -> str:
        db = SessionLocal()
        try:
            msg = db.query(EmailMessage_).filter(EmailMessage_.id == message_id).first()
            if not msg:
                return "Message not found"

            prompt = f"""Write a professional email reply to the following message.

Original subject: {msg.subject}
From: {msg.sender}
Original message: {msg.body[:1000]}

{"Additional context: " + context if context else ""}

Write a concise, professional reply:"""

            from src.llm_core import llm
            response = await llm.chat([
                {"role": "system", "content": "You are an AI email assistant. Write clear, professional replies."},
                {"role": "user", "content": prompt},
            ])
            return response["choices"][0]["message"]["content"]
        finally:
            db.close()


email_svc = EmailService()
