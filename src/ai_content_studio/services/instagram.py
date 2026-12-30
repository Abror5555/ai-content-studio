"""Instagram Graph API orqali rasm yoki Reels joylash.

Talablar: Instagram Business yoki Creator hisobi, unga bog'langan Facebook sahifa,
Meta ilovasida instagram_content_publish ruxsati bo'lgan uzoq muddatli token.
Instagram faylni o'zi yuklab oladi, shuning uchun backend internetdan ochiq
manzilda (PUBLIC_BASE_URL) bo'lishi kerak.
"""
from __future__ import annotations

import time
from typing import Callable

import httpx

from ..config import get_settings

GRAPH = "https://graph.facebook.com/v23.0"


def _cfg() -> tuple[str, str]:
    s = get_settings()
    if not (s.instagram_access_token and s.instagram_user_id):
        raise RuntimeError("INSTAGRAM_ACCESS_TOKEN va INSTAGRAM_USER_ID sozlanmagan")
    return s.instagram_access_token, s.instagram_user_id


def public_url(filename: str) -> str:
    base = get_settings().public_base_url.rstrip("/")
    if not base.startswith("https://"):
        raise RuntimeError("PUBLIC_BASE_URL https:// bilan boshlanadigan ochiq manzil bo'lishi kerak (masalan, Cloudflare Tunnel).")
    return f"{base}/media/{filename}"


def status() -> dict:
    s = get_settings()
    configured = bool(s.instagram_access_token and s.instagram_user_id)
    info: dict = {"configured": configured, "public_base_url": bool(s.public_base_url)}
    if configured:
        r = httpx.get(f"{GRAPH}/{s.instagram_user_id}", params={"fields": "username", "access_token": s.instagram_access_token}, timeout=30)
        if r.status_code < 400:
            info["username"] = r.json().get("username")
        else:
            info["warning"] = r.text[:300]
    return info


def publish(filename: str, *, kind: str, caption: str, on_progress: Callable[[float, str], None] | None = None) -> dict:
    token, user_id = _cfg()
    url = public_url(filename)
    data = {"caption": caption[:2200], "access_token": token}
    if kind == "video":
        data.update(media_type="REELS", video_url=url, share_to_feed="true")
    else:
        data.update(image_url=url)
    r = httpx.post(f"{GRAPH}/{user_id}/media", data=data, timeout=60)
    if r.status_code >= 400:
        raise RuntimeError(f"Instagram xatosi: {r.text[:400]}")
    container = r.json()["id"]

    for i in range(60):
        st = httpx.get(f"{GRAPH}/{container}", params={"fields": "status_code,status", "access_token": token}, timeout=30).json()
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code == "ERROR":
            raise RuntimeError(f"Instagram faylni qayta ishlay olmadi: {st.get('status')}")
        if on_progress:
            on_progress(min(0.9, 0.1 + i / 60), "Instagram faylni qayta ishlamoqda")
        time.sleep(5)
    else:
        raise TimeoutError("Instagram faylni qayta ishlashni tugatmadi")

    pub = httpx.post(f"{GRAPH}/{user_id}/media_publish", data={"creation_id": container, "access_token": token}, timeout=60)
    if pub.status_code >= 400:
        raise RuntimeError(f"Instagram joylash xatosi: {pub.text[:400]}")
    media_id = pub.json()["id"]
    link = httpx.get(f"{GRAPH}/{media_id}", params={"fields": "permalink", "access_token": token}, timeout=30).json().get("permalink")
    return {"media_id": media_id, "permalink": link}
