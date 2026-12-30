"""Xavfsizlik qatlami (B bandi).

Har so'rov quyidagi tartibda tekshiriladi (`SecurityMiddleware`):
  1. Host — faqat loopback nomlari va `ALLOWED_HOSTS`. Begona Host (DNS rebinding) → 400.
  2. Tarmoqqa ochiqlik — so'rov loopback bo'lmagan soket orqali kelsa yoki Host loopback bo'lmasa,
     `APP_ACCESS_TOKEN` majburiy; token yo'q bo'lsa → 503 (server hech narsa qilmaydi).
  3. Origin — POST/PUT/PATCH/DELETE uchun Origin o'zimizniki (yoki CORS ro'yxati, Capacitor) bo'lishi kerak.
  4. Token — o'rnatilgan bo'lsa `/api/*` uchun `x-app-token` (doimiy vaqtli taqqoslash).
Kalitlarni tahrirlash huquqi (`can_edit_secrets`) IP'ga emas, tokenga yoki to'liq lokal so'rovga bog'liq.
"""
from __future__ import annotations

import hmac
import ipaddress
import json
from typing import Iterable

from starlette.types import ASGIApp, Receive, Scope, Send

from .config import get_settings

LOOPBACK_NAMES = {"localhost", "localhost.localdomain", "ip6-localhost"}
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
# Token talab qilmaydigan API yo'llari
OPEN_API_PATHS = ("/api/health", "/api/youtube/callback")
# Proksi yoki tunnel orqali kelganini bildiradigan sarlavhalar
PROXY_HEADERS = (b"x-forwarded-for", b"forwarded", b"x-real-ip", b"cf-connecting-ip",
                 b"true-client-ip", b"x-forwarded-host", b"x-client-ip")
# Android ilova (Capacitor WebView) manbalari
APP_ORIGINS = {"capacitor://localhost", "http://localhost", "https://localhost"}


def is_loopback(host: str | None) -> bool:
    if not host:
        return False
    h = host.strip().strip("[]").lower()
    if h in LOOPBACK_NAMES:
        return True
    try:
        return ipaddress.ip_address(h).is_loopback
    except ValueError:
        return False


def split_host(host_header: str) -> str:
    """'example.com:8000' → 'example.com', '[::1]:8000' → '::1'."""
    h = host_header.strip().lower()
    if h.startswith("["):
        return h[1:h.index("]")] if "]" in h else h
    if h.count(":") == 1:
        return h.rsplit(":", 1)[0]
    return h


def allowed_hosts() -> set[str]:
    extra = {split_host(x) for x in get_settings().allowed_hosts.split(",") if x.strip()}
    return {"127.0.0.1", "::1"} | LOOPBACK_NAMES | extra


def _headers(scope: Scope) -> dict[bytes, bytes]:
    return {k.lower(): v for k, v in scope.get("headers", [])}


def token_ok(supplied: str | None) -> bool:
    token = get_settings().app_access_token
    if not token:
        return True
    return bool(supplied) and hmac.compare_digest(supplied.encode(), token.encode())


def request_is_local(scope: Scope) -> bool:
    """Brauzer shu kompyuterning o'zida: mijoz, server soketi va Host loopback, proksi sarlavhasi yo'q."""
    headers = _headers(scope)
    client = (scope.get("client") or ("", 0))[0]
    server = (scope.get("server") or ("", 0))[0]
    host = split_host(headers.get(b"host", b"").decode("latin-1"))
    if any(h in headers for h in PROXY_HEADERS):
        return False
    return is_loopback(client) and is_loopback(server) and is_loopback(host)


def can_edit_secrets(scope: Scope) -> bool:
    """Kalitlar va model sozlamalarini o'zgartirish huquqi.

    Token o'rnatilgan bo'lsa, middleware uni allaqachon tekshirgan. Tokensiz holatda faqat to'liq lokal
    so'rov: tunnel yoki proksi ortidagi so'rov "lokal" bo'lib ko'rinmaydi.
    """
    if get_settings().app_access_token:
        return True
    return request_is_local(scope)


def _origin_allowed(origin: str, scope: Scope, headers: dict[bytes, bytes], extra: Iterable[str]) -> bool:
    origin = origin.strip().rstrip("/").lower()
    if not origin or origin == "null":
        return False
    host_header = headers.get(b"host", b"").decode("latin-1").lower()
    scheme = scope.get("scheme", "http")
    own = {f"{scheme}://{host_header}"}
    allowed = own | APP_ORIGINS | {o.strip().rstrip("/").lower() for o in extra if o.strip()}
    return origin in allowed


class SecurityMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return
        settings = get_settings()
        headers = _headers(scope)
        path = scope.get("path", "")
        method = scope.get("method", "GET").upper()

        # 1. Host
        host = split_host(headers.get(b"host", b"").decode("latin-1"))
        if host not in allowed_hosts():
            await _reply(send, 400, "Ruxsat etilmagan Host sarlavhasi. Kerak bo'lsa ALLOWED_HOSTS ga qo'shing.")
            return

        # 2. Tarmoqqa ochiq bo'lsa token majburiy
        server = (scope.get("server") or ("", 0))[0]
        exposed = not is_loopback(server) or not is_loopback(host)
        if exposed and not settings.app_access_token:
            await _reply(send, 503, "Server tarmoqqa ochiq, lekin APP_ACCESS_TOKEN o'rnatilmagan. "
                                    "Xavfsizlik uchun so'rovlar bajarilmaydi.")
            return

        # 3. Origin (CSRF)
        if method in UNSAFE_METHODS:
            origin = headers.get(b"origin")
            if origin is not None:
                if not _origin_allowed(origin.decode("latin-1"), scope, headers, settings.cors_list):
                    await _reply(send, 403, "So'rov begona saytdan kelgan (Origin), rad etildi.")
                    return
            elif headers.get(b"sec-fetch-site", b"").lower() == b"cross-site":
                await _reply(send, 403, "So'rov begona saytdan kelgan, rad etildi.")
                return

        # 4. Token
        if (path.startswith("/api") and method != "OPTIONS" and not path.startswith(OPEN_API_PATHS)
                and not token_ok(headers.get(b"x-app-token", b"").decode("latin-1") or None)):
            await _reply(send, 401, "Kirish kaliti noto'g'ri")
            return

        await self.app(scope, receive, send)


async def _reply(send: Send, status: int, detail: str) -> None:
    body = json.dumps({"detail": detail}, ensure_ascii=False).encode()
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", b"application/json; charset=utf-8"),
                            (b"content-length", str(len(body)).encode())]})
    await send({"type": "http.response.body", "body": body})
