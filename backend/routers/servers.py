from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import httpx
from database import get_db

router = APIRouter()

class ServerCreate(BaseModel):
    name: str
    url: str
    api_key: str

class ServerUpdate(BaseModel):
    name: str | None = None
    url: str | None = None
    api_key: str | None = None

@router.get("/")
def list_servers():
    conn = get_db()
    rows = conn.execute("SELECT id, name, url, created_at FROM servers ORDER BY created_at").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.post("/")
def add_server(server: ServerCreate):
    if len(server.name) > 100:
        raise HTTPException(400, "Name too long")
    conn = get_db()
    count = conn.execute("SELECT COUNT(*) FROM servers").fetchone()[0]
    if count >= 5:
        raise HTTPException(400, "Maximum of 5 servers allowed")
    conn.execute(
        "INSERT INTO servers (name, url, api_key) VALUES (?, ?, ?)",
        (server.name.strip(), server.url.strip().rstrip("/"), server.api_key.strip())
    )
    conn.commit()
    id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.close()
    return {"id": id, "name": server.name}

@router.delete("/{server_id}")
def delete_server(server_id: int):
    conn = get_db()
    conn.execute("DELETE FROM servers WHERE id = ?", (server_id,))
    conn.commit()
    conn.close()
    return {"ok": True}

@router.get("/{server_id}/users")
async def get_users(server_id: int):
    conn = get_db()
    row = conn.execute("SELECT url, api_key FROM servers WHERE id = ?", (server_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, "Server not found")
    url, api_key = row["url"], row["api_key"]
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            resp = await client.get(f"{url}/api/v2", params={"apikey": api_key, "cmd": "get_users"})
            data = resp.json()
            users = data.get("response", {}).get("data", [])
            result = []
            for u in users:
                email = u.get("email", "")
                username = u.get("username") or u.get("friendly_name") or "Unknown"
                if email and email != "":
                    result.append({"username": username, "email": email})
            return result
        except Exception as e:
            raise HTTPException(502, f"Could not reach Tautulli: {str(e)}")

@router.post("/{server_id}/test")
async def test_server(server_id: int):
    conn = get_db()
    row = conn.execute("SELECT url, api_key FROM servers WHERE id = ?", (server_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, "Server not found")
    url, api_key = row["url"], row["api_key"]
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            resp = await client.get(f"{url}/api/v2", params={"apikey": api_key, "cmd": "get_server_info"})
            data = resp.json()
            if data.get("response", {}).get("result") == "success":
                return {"ok": True, "server": data["response"]["data"].get("pms_name", "Plex Server")}
            raise HTTPException(400, "Invalid API key or Tautulli unreachable")
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(502, f"Connection failed: {str(e)}")
