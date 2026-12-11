"""OpenAI Images API (gpt-image-1) orqali rasm yaratish."""
from __future__ import annotations

import base64

import httpx

from ..config import get_settings

SIZES = {"1:1": "1024x1024", "9:16": "1024x1536", "16:9": "1536x1024"}


def generate(prompt: str, *, aspect_ratio: str = "1:1", n: int = 1, quality: str = "medium") -> list[bytes]:
    s = get_settings()
    if not s.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY sozlanmagan")
    resp = httpx.post(
        "https://api.openai.com/v1/images/generations",
        headers={"Authorization": f"Bearer {s.openai_api_key}"},
        json={
            "model": s.openai_image_model,
            "prompt": prompt,
            "n": max(1, min(4, n)),
            "size": SIZES.get(aspect_ratio, "1024x1024"),
            "quality": quality,
        },
        timeout=180,
    )
    if resp.status_code >= 400:
        raise RuntimeError(f"OpenAI xatosi {resp.status_code}: {resp.text[:400]}")
    return [base64.b64decode(item["b64_json"]) for item in resp.json()["data"]]
