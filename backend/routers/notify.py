from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List
import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import base64
import httpx
from database import get_db

router = APIRouter()

class SendRequest(BaseModel):
    account_id: int
    recipients: List[str]
    subject: str
    body: str
    body_html: str | None = None

def send_via_smtp(account, recipients, subject, body, body_html=None):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = account["email_address"]
    msg["To"] = ", ".join(recipients)
    msg.attach(MIMEText(body, "plain"))
    if body_html:
        msg.attach(MIMEText(body_html, "html"))

    ctx = ssl.create_default_context()
    host = account["smtp_host"]
    port = account["smtp_port"]
    user = account["smtp_user"]
    password = account["smtp_password"]

    try:
        if account["smtp_use_tls"]:
            with smtplib.SMTP(host, port) as server:
                server.ehlo()
                server.starttls(context=ctx)
                server.login(user, password)
                server.sendmail(account["email_address"], recipients, msg.as_string())
        else:
            with smtplib.SMTP_SSL(host, port, context=ctx) as server:
                server.login(user, password)
                server.sendmail(account["email_address"], recipients, msg.as_string())
    except Exception as e:
        raise HTTPException(500, f"SMTP error: {str(e)}")

async def send_via_gmail_oauth(account, recipients, subject, body, body_html=None):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = account["email_address"]
    msg["To"] = ", ".join(recipients)
    msg.attach(MIMEText(body, "plain"))
    if body_html:
        msg.attach(MIMEText(body_html, "html"))

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()

    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://gmail.googleapis.com/gmail/v1/users/me/messages/send",
            headers={"Authorization": f"Bearer {account['oauth_token']}"},
            json={"raw": raw}
        )
        if resp.status_code == 401:
            raise HTTPException(401, "Gmail OAuth token expired — please reconnect your Gmail account")
        if resp.status_code != 200:
            raise HTTPException(500, f"Gmail API error: {resp.text}")

@router.post("/send")
async def send_notification(req: SendRequest):
    if not req.recipients:
        raise HTTPException(400, "No recipients specified")
    if not req.subject.strip():
        raise HTTPException(400, "Subject is required")
    if not req.body.strip():
        raise HTTPException(400, "Message body is required")

    conn = get_db()
    account = conn.execute(
        "SELECT * FROM email_accounts WHERE id = ?", (req.account_id,)
    ).fetchone()
    conn.close()

    if not account:
        raise HTTPException(404, "Email account not found")

    account = dict(account)

    if account["provider"] == "smtp":
        send_via_smtp(account, req.recipients, req.subject, req.body, req.body_html)
    elif account["provider"] == "gmail":
        await send_via_gmail_oauth(account, req.recipients, req.subject, req.body, req.body_html)
    else:
        raise HTTPException(400, "Unknown provider")

    return {"ok": True, "sent_to": len(req.recipients)}
