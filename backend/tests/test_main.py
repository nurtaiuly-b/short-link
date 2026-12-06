import pytest
from fastapi.testclient import TestClient

from main import app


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
