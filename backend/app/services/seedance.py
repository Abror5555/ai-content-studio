"""Seedance video (ByteDance) — rasmiy BytePlus ModelArk API orqali.

Hujjatlar: https://docs.byteplus.com/en/docs/modelark/seedance-2-5
  POST {base}/contents/generations/tasks       — vazifa yaratish
  GET  {base}/contents/generations/tasks/{id}  — holatni so'rash
Holatlar: queued, running, succeeded, failed, expired. Natija: content.video_url.
Narx ishlatilgan tokenga qarab (obuna emas). Kalit: BYTEPLUS_API_KEY (ARK API key).
"""
from __future__ import annotations

import time
from typing import Callable

import httpx

from ..config import get_settings

MODELS = {
    "flash": {"setting": "seedance_flash_model", "resolutions": ["480p", "720p"]},
    "pro": {"setting": "seedance_model", "resolutions": ["480p", "720p", "1080p"]},
}
MIN_SECONDS, MAX_SECONDS = 4, 30


def build_request(prompt: str, *, variant: str = "flash", aspect_ratio: str = "16:9", duration: int = 5,
                  resolution: str = "720p", generate_audio: bool = False, image_url: str | None = None) -> dict:
    s = get_settings()
    spec = MODELS.get(variant, MODELS["flash"])
    if resolution not in spec["resolutions"]:
        resolution = "720p"
    content: list[dict] = [{"type": "text", "text": prompt}]
    if image_url:
        content.append({"type": "image_url", "role": "first_frame", "image_url": {"url": image_url}})
    return {
        "model": getattr(s, spec["setting"]),
        "content": content,
        "ratio": aspect_ratio,
        "duration": max(MIN_SECONDS, min(MAX_SECONDS, int(duration))),
        "resolution": resolution,
        "generate_audio": generate_audio,
        "watermark": False,
    }


def generate_video(prompt: str, *, variant: str = "flash", aspect_ratio: str = "16:9", duration: int = 5,
                   resolution: str = "720p", generate_audio: bool = False, image_url: str | None = None,
                   on_progress: Callable[[float, str], None] | None = None,
                   poll_seconds: int = 10, timeout_seconds: int = 1800) -> bytes:
    s = get_settings()
    if not s.byteplus_api_key:
        raise RuntimeError("BYTEPLUS_API_KEY kiritilmagan")
    base = s.byteplus_base_url.rstrip("/")
    headers = {"Authorization": f"Bearer {s.byteplus_api_key}", "Content-Type": "application/json"}
    body = build_request(prompt, variant=variant, aspect_ratio=aspect_ratio, duration=duration,
                         resolution=resolution, generate_audio=generate_audio, image_url=image_url)
    resp = httpx.post(f"{base}/contents/generations/tasks", headers=headers, json=body, timeout=60)
    if resp.status_code >= 400:
        raise RuntimeError(f"Seedance xatosi {resp.status_code}: {resp.text[:400]}")
    task_id = resp.json()["id"]

    started = time.time()
    while True:
        elapsed = time.time() - started
        if elapsed > timeout_seconds:
            raise TimeoutError("Seedance javobi kutish vaqtidan oshib ketdi")
        if on_progress:
            on_progress(min(0.9, elapsed / 240), "Seedance video yaratmoqda")
        task = httpx.get(f"{base}/contents/generations/tasks/{task_id}", headers=headers, timeout=60).json()
        status = task.get("status")
        if status == "succeeded":
            break
        if status in ("failed", "expired", "cancelled"):
            err = task.get("error") or {}
            raise RuntimeError(f"Seedance vazifasi {status}: {err.get('message', err) if err else ''}")
        time.sleep(poll_seconds)

    url = (task.get("content") or {}).get("video_url")
    if not url:
        raise RuntimeError("Seedance video manzilini qaytarmadi")
    # Havola vaqtinchalik, shuning uchun darhol yuklab olamiz
    video = httpx.get(url, follow_redirects=True, timeout=600)
    video.raise_for_status()
    return video.content
