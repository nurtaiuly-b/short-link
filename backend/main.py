import os
import secrets
from contextlib import asynccontextmanager
from urllib.parse import urlparse

import psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

DATABASE_URL = os.environ["DATABASE_URL"]
STATS_FIELDS = ("country", "browser", "os", "device", "referrer")
BOTS = ("bot", "crawler", "spider", "preview", "facebookexternalhit", "whatsapp", "curl", "wget", "python")
BROWSERS = (("edg/", "Edge"), ("opr/", "Opera"), ("yabrowser", "Yandex"), ("firefox", "Firefox"),
            ("chrome", "Chrome"), ("safari", "Safari"))
SYSTEMS = (("android", "Android"), ("iphone", "iOS"), ("ipad", "iOS"), ("windows", "Windows"),
           ("mac os", "macOS"), ("linux", "Linux"))


def db():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def parse_ua(ua: str) -> tuple[str, str, str]:
    ua = ua.lower()
    if any(b in ua for b in BOTS):
        return "Bot", "Bot", "bot"
    browser = next((name for key, name in BROWSERS if key in ua), "Other")
    system = next((name for key, name in SYSTEMS if key in ua), "Other")
    return browser, system, "mobile" if "mobi" in ua else "desktop"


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
        conn.execute("""
            CREATE TABLE IF NOT EXISTS visits (
                id       BIGSERIAL PRIMARY KEY,
                code     TEXT NOT NULL REFERENCES links(code) ON DELETE CASCADE,
                at       TIMESTAMPTZ NOT NULL DEFAULT now(),
                country  TEXT,
                browser  TEXT,
                os       TEXT,
                device   TEXT,
                referrer TEXT
            )
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS visits_code_idx ON visits (code)")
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


@app.get("/api/links/{code}/stats")
def link_stats(code: str):
    with db() as conn:
        # field names come from the STATS_FIELDS constant, never from the request
        top = {
            f: conn.execute(
                f"SELECT {f} AS name, count(*) AS count FROM visits WHERE code = %s "
                f"GROUP BY {f} ORDER BY count DESC LIMIT 5",
                (code,),
            ).fetchall()
            for f in STATS_FIELDS
        }
        recent = conn.execute(
            "SELECT at, country, browser, os, device, referrer FROM visits "
            "WHERE code = %s ORDER BY at DESC LIMIT 10",
            (code,),
        ).fetchall()
    return {"top": top, "recent": recent}


@app.get("/{code}")
def redirect(code: str, request: Request):
    browser, system, device = parse_ua(request.headers.get("user-agent", ""))
    referrer = (urlparse(request.headers.get("referer", "")).hostname or "direct").removeprefix("www.")
    # set by the Cloudflare proxy; raw IPs are never stored
    country = request.headers.get("cf-ipcountry", "unknown")[:7]
    with db() as conn:
        row = conn.execute(
            "UPDATE links SET clicks = clicks + 1 WHERE code = %s RETURNING url", (code,)
        ).fetchone()
        if row:
            conn.execute(
                "INSERT INTO visits (code, country, browser, os, device, referrer) VALUES (%s, %s, %s, %s, %s, %s)",
                (code, country, browser, system, device, referrer),
            )
    if not row:
        raise HTTPException(404, "Link not found")
    return RedirectResponse(row["url"], status_code=302)


@app.delete("/api/links/{code}", status_code=204)
def delete_link(code: str):
    with db() as conn:
        deleted = conn.execute("DELETE FROM links WHERE code = %s", (code,)).rowcount
    if not deleted:
        raise HTTPException(404, "Link not found")
