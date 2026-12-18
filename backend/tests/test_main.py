import pytest
from fastapi.testclient import TestClient

from main import app, parse_ua


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    assert client.get("/api/health").json() == {"ok": True}


def test_link_lifecycle(client):
    created = client.post("/api/links", json={"url": "https://example.com"})
    assert created.status_code == 201
    code = created.json()["code"]

    assert {"code": code, "url": "https://example.com/", "clicks": 0} in client.get("/api/links").json()

    redirect = client.get(f"/{code}", follow_redirects=False)
    assert redirect.status_code == 302
    assert redirect.headers["location"] == "https://example.com/"
    client.get(f"/{code}", follow_redirects=False)
    assert {"code": code, "url": "https://example.com/", "clicks": 2} in client.get("/api/links").json()

    assert client.delete(f"/api/links/{code}").status_code == 204
    assert client.delete(f"/api/links/{code}").status_code == 404
    assert client.get(f"/{code}", follow_redirects=False).status_code == 404


@pytest.mark.parametrize("url", ["not a url", "javascript:alert(1)", "ftp://example.com", ""])
def test_rejects_invalid_url(client, url):
    assert client.post("/api/links", json={"url": url}).status_code == 422


def test_unknown_code_is_404(client):
    assert client.get("/does-not-exist", follow_redirects=False).status_code == 404


IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1"
WINDOWS_CHROME = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"


@pytest.mark.parametrize("ua, expected", [
    (IPHONE, ("Safari", "iOS", "mobile")),
    (WINDOWS_CHROME, ("Chrome", "Windows", "desktop")),
    ("TelegramBot (like TwitterBot)", ("Bot", "Bot", "bot")),
    ("", ("Other", "Other", "desktop")),
])
def test_parse_ua(ua, expected):
    assert parse_ua(ua) == expected


def test_visit_stats(client):
    code = client.post("/api/links", json={"url": "https://example.com"}).json()["code"]
    headers = {"user-agent": IPHONE, "referer": "https://t.me/some/chat", "cf-ipcountry": "KZ"}
    client.get(f"/{code}", headers=headers, follow_redirects=False)
    client.get(f"/{code}", headers=headers, follow_redirects=False)
    client.get(f"/{code}", headers={"user-agent": WINDOWS_CHROME}, follow_redirects=False)

    stats = client.get(f"/api/links/{code}/stats").json()
    recent = stats["recent"]
    assert len(recent) == 3
    assert recent[0]["browser"] == "Chrome" and recent[0]["at"] >= recent[1]["at"]
    stats = stats["top"]
    assert stats["country"] == [{"name": "KZ", "count": 2}, {"name": "unknown", "count": 1}]
    assert stats["device"] == [{"name": "mobile", "count": 2}, {"name": "desktop", "count": 1}]
    assert stats["referrer"] == [{"name": "t.me", "count": 2}, {"name": "direct", "count": 1}]

    client.delete(f"/api/links/{code}")
    assert client.get(f"/api/links/{code}/stats").json() == {
        "top": {f: [] for f in ("country", "browser", "os", "device", "referrer")},
        "recent": [],
    }
