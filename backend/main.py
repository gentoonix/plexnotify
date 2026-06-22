from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import os

from database import init_db
from routers import servers, email_accounts, notify

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app = FastAPI(title="PlexNotify", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(servers.router, prefix="/api/servers", tags=["servers"])
app.include_router(email_accounts.router, prefix="/api/email", tags=["email"])
app.include_router(notify.router, prefix="/api/notify", tags=["notify"])

frontend_dir = os.environ.get("FRONTEND_DIR", "/app/frontend")
app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
