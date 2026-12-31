"""B bandi: XSS, Host, Origin, tarmoqda token majburiyligi, kalit tahriri huquqi, maxfiy fayllar huquqi."""
import asyncio
import json
import os

import pytest
from fastapi.testclient import TestClient

from ai_content_studio import paths, security

LOCAL = "http://127.0.0.1:8000"


def _client(base=LOCAL, ip="127.0.0.1"):
    from ai_content_studio.main import app
    return TestClient(app, base_url=base, client=(ip, 50000))


# --- XSS: /api/youtube/callback ------------------------------------------------

def test_callback_error_is_escaped(client):
    r = client.get("/api/youtube/callback", params={"error": "<script>alert(1)</script>"})
    assert r.status_code == 400
    assert "<script>alert(1)" not in r.text and "&lt;script&gt;alert(1)&lt;/script&gt;" in r.text
    csp = r.headers["content-security-policy"]
    assert "default-src 'none'" in csp and "script-src 'sha256-" in csp and "'unsafe-inline'" not in csp.split("script-src")[1]


def test_callback_exception_text_is_escaped(client, monkeypatch):
    from ai_content_studio.services import youtube

    def boom(state, code):
        raise RuntimeError('<img src=x onerror="alert(document.domain)">')

    monkeypatch.setattr(youtube, "handle_callback", boom)
    r = client.get("/api/youtube/callback", params={"state": "s", "code": "c"})
    assert r.status_code == 400 and "<img" not in r.text and "&lt;img" in r.text


def test_callback_success_page_has_only_hashed_script(client, monkeypatch):
    from ai_content_studio.services import youtube

    monkeypatch.setattr(youtube, "handle_callback", lambda state, code: None)
    r = client.get("/api/youtube/callback", params={"state": "s", "code": "c"})
    assert r.status_code == 200 and r.text.count("<script>") == 1


# --- Host ----------------------------------------------------------------------

@pytest.mark.parametrize("host", ["evil.com", "evil.com:8000", "192.168.1.50:8000", "127.0.0.1.evil.com"])
def test_foreign_host_rejected(client, host):
    r = client.get("/api/health", headers={"host": host})
    assert r.status_code == 400


@pytest.mark.parametrize("host", ["127.0.0.1:8000", "localhost:8000", "localhost", "[::1]:8000"])
def test_loopback_host_allowed(client, host):
    assert client.get("/api/health", headers={"host": host}).status_code == 200


def test_allowed_host_requires_token(settings_env):
    settings_env(ALLOWED_HOSTS="studio.example.com", APP_ACCESS_TOKEN="")
    c = _client("https://studio.example.com")
    assert c.get("/api/health").status_code == 503  # tarmoqqa ochiq, lekin token yo'q
    settings_env(ALLOWED_HOSTS="studio.example.com", APP_ACCESS_TOKEN="t0k3n-long-enough")
    c = _client("https://studio.example.com")
    assert c.get("/api/health").status_code == 200
    assert c.get("/api/providers").status_code == 401
    assert c.get("/api/providers", headers={"x-app-token": "t0k3n-long-enough"}).status_code == 200
    assert c.get("/api/providers", headers={"x-app-token": "wrong"}).status_code == 401


# --- Server soketi loopback emas (uvicorn --host 0.0.0.0) ------------------------

def _call(scope_overrides: dict, headers: list[tuple[bytes, bytes]]) -> int:
    from ai_content_studio.main import app

    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "GET",
             "scheme": "http", "path": "/api/health", "raw_path": b"/api/health", "query_string": b"",
             "root_path": "", "headers": headers, "client": ("127.0.0.1", 5000), "server": ("127.0.0.1", 8000)}
    scope.update(scope_overrides)
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(msg):
        sent.append(msg)

    asyncio.run(security.SecurityMiddleware(app)(scope, receive, send))
    return next(m["status"] for m in sent if m["type"] == "http.response.start")


def test_non_loopback_socket_without_token_is_refused(settings_env):
    settings_env(APP_ACCESS_TOKEN="")
    # Host sarlavhasi 127.0.0.1 bo'lsa ham, so'rov LAN soketi orqali kelgan
    assert _call({"server": ("192.168.1.10", 8000)}, [(b"host", b"127.0.0.1:8000")]) == 503
    assert _call({}, [(b"host", b"127.0.0.1:8000")]) == 200


def test_non_loopback_socket_with_token_works(settings_env):
    settings_env(APP_ACCESS_TOKEN="secret-token-123", ALLOWED_HOSTS="192.168.1.10")
    assert _call({"server": ("192.168.1.10", 8000), "client": ("192.168.1.20", 5000)},
                 [(b"host", b"192.168.1.10:8000")]) == 200


# --- Origin (CSRF) ---------------------------------------------------------------

ENHANCE = {"idea": "tog'dagi qal'a"}


@pytest.mark.parametrize("origin", ["https://evil.com", "http://127.0.0.1:9999", "null", "http://localhost:3001"])
def test_foreign_origin_post_rejected(client, origin):
    r = client.post("/api/prompts/enhance", json=ENHANCE, headers={"origin": origin})
    assert r.status_code == 403


@pytest.mark.parametrize("origin", ["http://127.0.0.1:8000", "capacitor://localhost", "http://localhost",
                                    "http://localhost:3000"])
def test_own_and_app_origins_allowed(client, origin):
    r = client.post("/api/prompts/enhance", json=ENHANCE, headers={"origin": origin})
    assert r.status_code == 200


def test_post_without_origin_allowed_but_cross_site_fetch_rejected(client):
    assert client.post("/api/prompts/enhance", json=ENHANCE).status_code == 200  # curl, testlar
    r = client.post("/api/prompts/enhance", json=ENHANCE, headers={"sec-fetch-site": "cross-site"})
    assert r.status_code == 403


def test_cross_site_multipart_upload_rejected(client):
    r = client.post("/api/assets/upload", files={"file": ("a.png", b"x")}, headers={"origin": "https://evil.com"})
    assert r.status_code == 403


def test_cross_site_delete_rejected(client):
    assert client.delete("/api/studio/projects/abc", headers={"origin": "https://evil.com"}).status_code == 403


def test_foreign_origin_get_is_harmless(client):
    """GET o'zgartirish qilmaydi; javobni o'qishni CORS taqiqlaydi (Access-Control-Allow-Origin yo'q)."""
    r = client.get("/api/providers", headers={"origin": "https://evil.com"})
    assert r.status_code == 200 and "access-control-allow-origin" not in r.headers


# --- Kalit tahriri huquqi --------------------------------------------------------

KEYS = {"keys": {"gemini_api_key": "AIza-test-value-1234567"}}


def test_keys_editable_from_local_browser(client):
    r = client.post("/api/setup/keys", json=KEYS)
    assert r.status_code == 200
    client.post("/api/setup/keys", json={"clear": ["gemini_api_key"]})


@pytest.mark.parametrize("header", ["x-forwarded-for", "cf-connecting-ip", "forwarded", "x-real-ip", "true-client-ip"])
def test_keys_not_editable_through_tunnel(client, header):
    """Tunnel (cloudflared, ngrok) 127.0.0.1 dan ulanadi, lekin proksi sarlavhasini qo'shadi."""
    r = client.post("/api/setup/keys", json=KEYS, headers={header: "203.0.113.7"})
    assert r.status_code == 403
    st = client.get("/api/setup/status", headers={header: "203.0.113.7"}).json()
    assert st["can_edit"] is False


def test_keys_not_editable_from_lan_client(settings_env):
    settings_env(APP_ACCESS_TOKEN="")
    # mijoz LAN'dan, lekin server loopback soketda (masalan, port-forward): baribir lokal emas
    c = _client(ip="192.168.1.20")
    assert c.post("/api/setup/keys", json=KEYS).status_code == 403


def test_keys_editable_with_token_through_tunnel(settings_env):
    settings_env(APP_ACCESS_TOKEN="tok-123456789", ALLOWED_HOSTS="studio.example.com")
    c = _client("https://studio.example.com")
    hdr = {"x-forwarded-for": "203.0.113.7", "origin": "https://studio.example.com"}
    assert c.post("/api/setup/keys", json=KEYS, headers=hdr).status_code == 401
    r = c.post("/api/setup/keys", json=KEYS, headers={**hdr, "x-app-token": "tok-123456789"})
    assert r.status_code == 200
    c.post("/api/setup/keys", json={"clear": ["gemini_api_key"]}, headers={**hdr, "x-app-token": "tok-123456789"})


# --- Maxfiy fayllar huquqi -------------------------------------------------------

@pytest.mark.skipif(os.name == "nt", reason="POSIX huquqlari")
def test_secrets_json_is_private(client):
    client.post("/api/setup/keys", json=KEYS)
    from ai_content_studio.config import secrets_path

    assert secrets_path().stat().st_mode & 0o777 == 0o600
    client.post("/api/setup/keys", json={"clear": ["gemini_api_key"]})


@pytest.mark.skipif(os.name == "nt", reason="POSIX huquqlari")
def test_youtube_token_is_private(monkeypatch):
    from ai_content_studio.services import youtube

    class Creds:
        def to_json(self):
            return json.dumps({"token": "ya29.secret", "refresh_token": "1//r"})

    class Flow:
        code_verifier = None
        credentials = Creds()

        def fetch_token(self, code):
            assert code == "c"

    monkeypatch.setattr(youtube, "_flow", lambda state=None: Flow())
    youtube._pending["st"] = None
    youtube.handle_callback("st", "c")
    p = youtube._token_path()
    assert p.stat().st_mode & 0o777 == 0o600 and "ya29.secret" in p.read_text()
    p.unlink()


@pytest.mark.skipif(os.name == "nt", reason="POSIX huquqlari")
def test_write_private_replaces_open_file(tmp_path):
    p = tmp_path / "s.json"
    p.write_text("old")
    os.chmod(p, 0o644)
    paths.write_private(p, "new")
    assert p.read_text() == "new" and p.stat().st_mode & 0o777 == 0o600
