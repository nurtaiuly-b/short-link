import secrets

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

app = FastAPI()

links: dict[str, str] = {}

class LinkIn(BaseModel):
    url: HttpUrl  


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/links", status_code=201)
def create_link(data: LinkIn):
    code = secrets.token_urlsafe(4)  
    links[code] = str(data.url)
    return {"code": code, "url": links[code]}


@app.get("/api/links")
def list_links():
    return [{"code": c, "url": u} for c, u in links.items()]


@app.get("/{code}")
def redirect(code: str):
    if code not in links:
        raise HTTPException(404, "Link not found")
    return RedirectResponse(links[code], status_code=302)

@app.delete("/api/links/{code}", status_code=204)
def delete_link(code: str):
    if code not in links:
        raise HTTPException(404, "Link not found")
    del links[code]
    