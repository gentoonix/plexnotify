from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from database import get_db

router = APIRouter()

class SMTPAccount(BaseModel):
    name: str
    email_address: str
    smtp_host: str
    smtp_port: int = 587
    smtp_user: str
    smtp_password: str
    smtp_use_tls: bool = True

class GmailOAuthAccount(BaseModel):
    name: str
    email_address: str
    oauth_token: str
    oauth_refresh_token: str

@router.get("/")
def list_accounts():
    conn = get_db()
    rows = conn.execute(
        "SELECT id, name, provider, email_address, smtp_host, smtp_port, created_at FROM email_accounts ORDER BY created_at"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.post("/smtp")
def add_smtp_account(account: SMTPAccount):
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM email_accounts").fetchone()[0]
    if count >= 3:
        raise HTTPException(400, "Maximum of 3 email accounts allowed")
    conn.execute(
        """INSERT INTO email_accounts 
           (name, provider, email_address, smtp_host, smtp_port, smtp_user, smtp_password, smtp_use_tls)
           VALUES (?, 'smtp', ?, ?, ?, ?, ?, ?)""",
        (account.name, account.email_address, account.smtp_host,
         account.smtp_port, account.smtp_user, account.smtp_password,
         1 if account.smtp_use_tls else 0)
    )
    conn.commit()
    conn.close()
    return {"ok": True}

@router.post("/gmail")
def add_gmail_account(account: GmailOAuthAccount):
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM email_accounts").fetchone()[0]
    if count >= 3:
        raise HTTPException(400, "Maximum of 3 email accounts allowed")
    conn.execute(
        """INSERT INTO email_accounts
           (name, provider, email_address, oauth_token, oauth_refresh_token)
           VALUES (?, 'gmail', ?, ?, ?)""",
        (account.name, account.email_address, account.oauth_token, account.oauth_refresh_token)
    )
    conn.commit()
    conn.close()
    return {"ok": True}

@router.delete("/{account_id}")
def delete_account(account_id: int):
    conn = get_db()
    conn.execute("DELETE FROM email_accounts WHERE id = ?", (account_id,))
    conn.commit()
    conn.close()
    return {"ok": True}
