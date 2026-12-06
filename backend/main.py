import os
import secrets
from contextlib import asynccontextmanager

import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

DATABASE_URL = os.environ["DATABASE_URL"]


def db():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


@asynccontextmanager
async def lifespan(app: FastAPI):
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS links (
                code       TEXT PRIMARY KEY,
                url        TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
        """)
        conn.execute("ALTER TABLE links ADD COLUMN IF NOT EXISTS clicks INTEGER NOT NULL DEFAULT 0")
    yield


app = FastAPI(lifespan=lifespan)


class LinkIn(BaseModel):
    url: HttpUrl


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/links", status_code=201)
def create_link(data: LinkIn):
    code = secrets.token_urlsafe(4)
    with db() as conn:
        return conn.execute(
            "INSERT INTO links (code, url) VALUES (%s, %s) RETURNING code, url, clicks",
            (code, str(data.url)),
        ).fetchone()


@app.get("/api/links")
def list_links():
    with db() as conn:
        return conn.execute("SELECT code, url, clicks FROM links ORDER BY created_at DESC").fetchall()


@app.get("/{code}")
def redirect(code: str):
    with db() as conn:
        row = conn.execute(
            "UPDATE links SET clicks = clicks + 1 WHERE code = %s RETURNING url", (code,)
        ).fetchone()
    if not row:
        raise HTTPException(404, "Link not found")
    return RedirectResponse(row["url"], status_code=302)


@app.delete("/api/links/{code}", status_code=204)
def delete_link(code: str):
    with db() as conn:
        deleted = conn.execute("DELETE FROM links WHERE code = %s", (code,)).rowcount
    if not deleted:
        raise HTTPException(404, "Link not found")
