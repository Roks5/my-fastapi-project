import os
import secrets
import sqlite3
import string
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

DATA_DIR = os.getenv("DATA_DIR", "data")
DB_PATH = os.path.join(DATA_DIR, "shorturl.db")
ALPHABET = string.ascii_letters + string.digits
ID_LENGTH = 6


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = get_conn()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS urls (
                short_id   TEXT PRIMARY KEY,
                full_url   TEXT    NOT NULL,
                created_at TEXT    NOT NULL,
                clicks     INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Short URL Service", version="1.0.0", lifespan=lifespan)


class ShortenRequest(BaseModel):
    url: HttpUrl


class ShortenResponse(BaseModel):
    short_id: str
    short_url: str
    full_url: str


class StatsResponse(BaseModel):
    short_id: str
    full_url: str
    created_at: str
    clicks: int


def generate_id() -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(ID_LENGTH))


@app.post("/shorten", response_model=ShortenResponse, status_code=201)
def shorten(body: ShortenRequest, request: Request):
    full_url = str(body.url)
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT short_id FROM urls WHERE full_url = ?", (full_url,)
        ).fetchone()
        if row:
            short_id = row["short_id"]
        else:
            while True:
                short_id = generate_id()
                try:
                    conn.execute(
                        "INSERT INTO urls (short_id, full_url, created_at) VALUES (?, ?, ?)",
                        (short_id, full_url, datetime.now(timezone.utc).isoformat()),
                    )
                    conn.commit()
                    break
                except sqlite3.IntegrityError:
                    continue
        return ShortenResponse(
            short_id=short_id,
            short_url=f"{str(request.base_url).rstrip('/')}/{short_id}",
            full_url=full_url,
        )
    finally:
        conn.close()


@app.get("/stats/{short_id}", response_model=StatsResponse)
def stats(short_id: str):
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM urls WHERE short_id = ?", (short_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Short URL not found")
        return StatsResponse(**dict(row))
    finally:
        conn.close()


@app.get("/{short_id}")
def redirect(short_id: str):
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT full_url FROM urls WHERE short_id = ?", (short_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Short URL not found")
        conn.execute("UPDATE urls SET clicks = clicks + 1 WHERE short_id = ?", (short_id,))
        conn.commit()
        return RedirectResponse(url=row["full_url"], status_code=307)
    finally:
        conn.close()
