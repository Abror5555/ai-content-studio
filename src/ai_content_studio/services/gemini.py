"""Google Gemini API: rasm yaratish (Nano Banana) — generateContent orqali.

Video endi `omni.py` da (Gemini Omni, Interactions API). Gemini API'dagi Veo modellari yopilgan.
"""
from __future__ import annotations

import base64

import httpx

from .. import models
from ..config import get_settings
from . import usage

BASE = "https://generativelanguage.googleapis.com/v1beta"
IMAGE_SIZE = "1K"  # so'rovda imageSize berilmaydi — standart chiqish 1K (narx shu kalit bo'yicha)


def key() -> str:
    k = get_settings().gemini_api_key
    if not k:
        raise RuntimeError("GEMINI_API_KEY sozlanmagan")
    return k


def headers() -> dict[str, str]:
    return {"x-goog-api-key": key(), "Content-Type": "application/json"}


def _mime(data: bytes) -> str:
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return "image/png"


def build_image_request(prompt: str, *, aspect_ratio: str = "1:1", refs: list[bytes] | None = None) -> dict:
    """refs: qahramon namunalari (birinchi bo'lib beriladi), keyin matn."""
    parts: list[dict] = [{"inlineData": {"mimeType": _mime(r), "data": base64.b64encode(r).decode()}}
                         for r in (refs or [])]
    parts.append({"text": prompt})
    return {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": aspect_ratio}},
    }


def generate_image(prompt: str, *, aspect_ratio: str = "1:1", refs: list[bytes] | None = None) -> list[bytes]:
    spec = models.require("image.gemini")
    max_refs = int(spec.extra.get("max_refs", 3))
    body = build_image_request(prompt, aspect_ratio=aspect_ratio, refs=(refs or [])[:max_refs])
    resp = httpx.post(f"{BASE}/models/{spec.id}:generateContent", headers=headers(), json=body, timeout=240)
    if resp.status_code >= 400:
        models.check_response("image.gemini", spec.id, resp.status_code, resp.text)
        raise RuntimeError(f"Gemini xatosi {resp.status_code}: {resp.text[:400]}")
    data = resp.json()
    images: list[bytes] = []
    for cand in data.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                images.append(base64.b64decode(inline["data"]))
    if not images:
        raise RuntimeError("Gemini rasm qaytarmadi (xavfsizlik filtri yoki prompt muammosi bo'lishi mumkin)")
    usage.record("gemini", spec.id, images=len(images), size=IMAGE_SIZE,
                 input_tokens=(data.get("usageMetadata") or {}).get("promptTokenCount", 0))
    return images
