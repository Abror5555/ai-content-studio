"""Gemini Omni (Google video) — Interactions API orqali.

    POST https://generativelanguage.googleapis.com/v1beta/interactions
    {"model": "...", "input": "matn" | [{"type": "image", ...}, {"type": "text", ...}],
     "response_format": {"type": "video", "aspect_ratio": "16:9", "resolution": "720p", "duration": "8s"}}
Javobda video `steps[]` (type=model_output) → `content[]` (type=video): base64 `data` yoki `uri`.
Model ovozni o'zi yaratadi; montajda diktor ovozi uning o'rniga qo'yiladi.
"""
from __future__ import annotations

import base64
from typing import Callable

import httpx

from .. import models
from . import gemini, usage

URL = f"{gemini.BASE}/interactions"


def build_request(spec: models.ModelSpec, prompt: str, *, aspect_ratio: str = "16:9", duration: int = 8,
                  resolution: str = "720p", first_frame: bytes | None = None,
                  refs: list[bytes] | None = None) -> dict:
    aspects = spec.extra.get("aspects") or ["16:9", "9:16"]
    lo, hi = int(spec.extra.get("min", 3)), int(spec.extra.get("max", 15))
    resolutions = spec.extra.get("resolutions") or ["720p"]
    images = ([first_frame] if first_frame else []) + list(refs or [])[: int(spec.extra.get("max_refs", 6))]
    text = prompt
    if first_frame:
        text = "Start the video exactly from the first provided image (use it as the first frame). " + prompt
    payload: str | list = text
    if images:
        payload = [{"type": "image", "data": base64.b64encode(img).decode(), "mime_type": gemini._mime(img)}
                   for img in images] + [{"type": "text", "text": text}]
    return {
        "model": spec.id,
        "input": payload,
        "response_format": {
            "type": "video",
            "aspect_ratio": aspect_ratio if aspect_ratio in aspects else "16:9",
            "resolution": resolution if resolution in resolutions else "720p",
            "duration": f"{max(lo, min(hi, int(duration)))}s",
        },
    }


def _extract_video(data: dict) -> dict | None:
    for step in data.get("steps") or []:
        if step.get("type") != "model_output":
            continue
        for item in step.get("content") or []:
            if item.get("type") == "video":
                return item
    return None


def generate_video(prompt: str, *, aspect_ratio: str = "16:9", duration_seconds: int = 8, resolution: str = "720p",
                   first_frame: bytes | None = None, refs: list[bytes] | None = None,
                   on_progress: Callable[[float, str], None] | None = None, timeout_seconds: int = 900) -> bytes:
    spec = models.require("video.omni")
    body = build_request(spec, prompt, aspect_ratio=aspect_ratio, duration=duration_seconds,
                         resolution=resolution, first_frame=first_frame, refs=refs)
    if on_progress:
        on_progress(0.1, "Gemini Omni video yaratmoqda")
    resp = httpx.post(URL, headers=gemini.headers(), json=body, timeout=timeout_seconds)
    if resp.status_code >= 400:
        models.check_response("video.omni", spec.id, resp.status_code, resp.text)
        raise RuntimeError(f"Gemini Omni xatosi {resp.status_code}: {resp.text[:400]}")
    data = resp.json()
    if data.get("status") not in (None, "completed"):
        raise RuntimeError(f"Gemini Omni vazifasi tugamadi: {data.get('status')}")
    item = _extract_video(data)
    if not item:
        raise RuntimeError("Gemini Omni video qaytarmadi (xavfsizlik filtri bo'lishi mumkin)")
    if item.get("data"):
        video = base64.b64decode(item["data"])
    elif item.get("uri"):
        r = httpx.get(item["uri"], headers={"x-goog-api-key": gemini.key()}, follow_redirects=True, timeout=600)
        r.raise_for_status()
        video = r.content
    else:
        raise RuntimeError("Gemini Omni javobida video ma'lumoti yo'q")
    seconds = int(body["response_format"]["duration"].rstrip("s"))
    usage.record("gemini", spec.id, seconds=seconds, resolution=body["response_format"]["resolution"])
    if on_progress:
        on_progress(1.0, "Gemini Omni video tayyor")
    return video
