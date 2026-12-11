"""Google Gemini API: rasm (Gemini image) va video (Veo) yaratish.

Veo pullik model: har bir soniya video uchun Google hisobingizdan to'lov olinadi.
"""
from __future__ import annotations

import base64
import time
from typing import Callable

import httpx

from ..config import get_settings

BASE = "https://generativelanguage.googleapis.com/v1beta"


def _key() -> str:
    key = get_settings().gemini_api_key
    if not key:
        raise RuntimeError("GEMINI_API_KEY sozlanmagan")
    return key


def _headers() -> dict[str, str]:
    return {"x-goog-api-key": _key(), "Content-Type": "application/json"}


def generate_image(prompt: str, *, aspect_ratio: str = "1:1") -> list[bytes]:
    s = get_settings()
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {"aspectRatio": aspect_ratio},
        },
    }
    resp = httpx.post(f"{BASE}/models/{s.gemini_image_model}:generateContent", headers=_headers(), json=body, timeout=180)
    if resp.status_code >= 400:
        raise RuntimeError(f"Gemini xatosi {resp.status_code}: {resp.text[:400]}")
    images: list[bytes] = []
    for cand in resp.json().get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                images.append(base64.b64decode(inline["data"]))
    if not images:
        raise RuntimeError("Gemini rasm qaytarmadi (xavfsizlik filtri yoki prompt muammosi bo'lishi mumkin)")
    return images


def generate_video(
    prompt: str,
    *,
    aspect_ratio: str = "16:9",
    duration_seconds: int = 8,
    negative_prompt: str = "",
    on_progress: Callable[[float, str], None] | None = None,
    poll_seconds: int = 10,
    timeout_seconds: int = 900,
) -> bytes:
    """Veo bilan bitta klip yaratadi va mp4 baytlarini qaytaradi (bir necha daqiqa davom etadi)."""
    s = get_settings()
    params: dict = {"aspectRatio": aspect_ratio, "durationSeconds": duration_seconds}
    if negative_prompt:
        params["negativePrompt"] = negative_prompt
    resp = httpx.post(
        f"{BASE}/models/{s.veo_model}:predictLongRunning",
        headers=_headers(),
        json={"instances": [{"prompt": prompt}], "parameters": params},
        timeout=60,
    )
    if resp.status_code >= 400:
        raise RuntimeError(f"Veo xatosi {resp.status_code}: {resp.text[:400]}")
    op_name = resp.json()["name"]

    started = time.time()
    while True:
        elapsed = time.time() - started
        if elapsed > timeout_seconds:
            raise TimeoutError("Veo javobi kutish vaqtidan oshib ketdi")
        if on_progress:
            on_progress(min(0.9, elapsed / 180), "Veo video yaratmoqda")
        op = httpx.get(f"{BASE}/{op_name}", headers=_headers(), timeout=60).json()
        if op.get("done"):
            break
        time.sleep(poll_seconds)

    if "error" in op:
        raise RuntimeError(f"Veo xatosi: {op['error'].get('message', op['error'])}")
    samples = op.get("response", {}).get("generateVideoResponse", {}).get("generatedSamples", [])
    if not samples:
        raise RuntimeError("Veo video qaytarmadi (xavfsizlik filtri bo'lishi mumkin)")
    uri = samples[0]["video"]["uri"]
    video = httpx.get(uri, headers={"x-goog-api-key": _key()}, follow_redirects=True, timeout=300)
    video.raise_for_status()
    return video.content
