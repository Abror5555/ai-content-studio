"""Seedance video (ByteDance) — rasmiy BytePlus ModelArk API orqali.

Hujjatlar: https://docs.byteplus.com/en/docs/ModelArk/create-video-generation-task-api
  POST {base}/contents/generations/tasks       — vazifa yaratish
  GET  {base}/contents/generations/tasks/{id}  — holatni so'rash
Holatlar: queued, running, succeeded, failed, expired. Natija: content.video_url (vaqtinchalik havola).
Birinchi kadr: content[] ga {"type": "image_url", "role": "first_frame", "image_url": {"url": "data:image/png;base64,..."}},
bunda `ratio` = "adaptive". Narx tokenga qarab. Kalit: BYTEPLUS_API_KEY.
"""
from __future__ import annotations

import base64
import time
from typing import Callable

import httpx

from .. import models
from ..config import get_settings
from . import usage

VARIANT_ROLE = {"flash": "video.seedance_flash", "pro": "video.seedance"}
MIN_SECONDS, MAX_SECONDS = 4, 30


def _data_url(img: bytes) -> str:
    from .gemini import _mime

    return f"data:{_mime(img)};base64,{base64.b64encode(img).decode()}"


def build_request(prompt: str, *, variant: str = "flash", aspect_ratio: str = "16:9", duration: int = 5,
                  resolution: str = "720p", generate_audio: bool = False,
                  first_frame: bytes | None = None, image_url: str | None = None) -> dict:
    spec = models.require(VARIANT_ROLE.get(variant, "video.seedance_flash"))
    resolutions = spec.extra.get("resolutions") or ["720p"]
    if resolution not in resolutions:
        resolution = "720p" if "720p" in resolutions else resolutions[0]
    content: list[dict] = [{"type": "text", "text": prompt}]
    frame_url = _data_url(first_frame) if first_frame else image_url
    if frame_url:
        content.append({"type": "image_url", "role": "first_frame", "image_url": {"url": frame_url}})
    lo, hi = int(spec.extra.get("min", MIN_SECONDS)), int(spec.extra.get("max", MAX_SECONDS))
    return {
        "model": spec.id,
        "content": content,
        "ratio": "adaptive" if frame_url else aspect_ratio,  # birinchi kadrda faqat adaptive
        "duration": max(lo, min(hi, int(duration))),
        "resolution": resolution,
        "generate_audio": generate_audio,  # diktor ovozi alohida, montajda qo'yiladi
        "watermark": False,
    }


def submit(body: dict) -> str:
    s = get_settings()
    if not s.byteplus_api_key:
        raise RuntimeError("BYTEPLUS_API_KEY kiritilmagan")
    resp = httpx.post(f"{s.byteplus_base_url.rstrip('/')}/contents/generations/tasks", headers=_headers(),
                      json=body, timeout=60)
    if resp.status_code >= 400:
        role = next((r for v, r in VARIANT_ROLE.items() if models.resolve(r) == body.get("model")), "video.seedance")
        models.check_response(role, body.get("model", ""), resp.status_code, resp.text)
        raise RuntimeError(f"Seedance xatosi {resp.status_code}: {resp.text[:400]}")
    return resp.json()["id"]


def _headers() -> dict:
    return {"Authorization": f"Bearer {get_settings().byteplus_api_key}", "Content-Type": "application/json"}


def wait(task_id: str, *, on_progress: Callable[[float, str], None] | None = None, poll_seconds: int = 10,
         timeout_seconds: int = 1800) -> dict:
    base = get_settings().byteplus_base_url.rstrip("/")
    started = time.time()
    while True:
        elapsed = time.time() - started
        if elapsed > timeout_seconds:
            raise TimeoutError("Seedance javobi kutish vaqtidan oshib ketdi")
        if on_progress:
            on_progress(min(0.9, elapsed / 240), "Seedance video yaratmoqda")
        task = httpx.get(f"{base}/contents/generations/tasks/{task_id}", headers=_headers(), timeout=60).json()
        status = task.get("status")
        if status == "succeeded":
            return task
        if status in ("failed", "expired", "cancelled"):
            err = task.get("error") or {}
            raise RuntimeError(f"Seedance vazifasi {status}: {err.get('message', err) if err else ''}")
        time.sleep(poll_seconds)


def download(task: dict, body: dict) -> bytes:
    url = (task.get("content") or {}).get("video_url")
    if not url:
        raise RuntimeError("Seedance video manzilini qaytarmadi")
    video = httpx.get(url, follow_redirects=True, timeout=600)  # havola vaqtinchalik — darhol yuklanadi
    video.raise_for_status()
    u = task.get("usage") or {}
    usage.record("seedance", body["model"], seconds=body["duration"], resolution=body["resolution"],
                 output_tokens=u.get("completion_tokens") or u.get("total_tokens") or 0)
    return video.content


def generate_video(prompt: str, *, variant: str = "flash", aspect_ratio: str = "16:9", duration: int = 5,
                   resolution: str = "720p", generate_audio: bool = False, first_frame: bytes | None = None,
                   on_progress: Callable[[float, str], None] | None = None, on_submitted: Callable[[str], None] | None = None,
                   task_id: str | None = None, poll_seconds: int = 10, timeout_seconds: int = 1800) -> bytes:
    """`task_id` berilsa yangi vazifa yaratilmaydi (qayta yoqilgandan keyin davom ettirish)."""
    body = build_request(prompt, variant=variant, aspect_ratio=aspect_ratio, duration=duration,
                         resolution=resolution, generate_audio=generate_audio, first_frame=first_frame)
    if not task_id:
        task_id = submit(body)
        if on_submitted:
            on_submitted(task_id)
    task = wait(task_id, on_progress=on_progress, poll_seconds=poll_seconds, timeout_seconds=timeout_seconds)
    return download(task, body)
