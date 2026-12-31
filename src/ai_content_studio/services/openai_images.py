"""OpenAI Images API (GPT-Image 2.6 Flare / Sunburst).

Qahramon namunalari berilsa `/v1/images/edits` (multipart `image[]`) ishlatiladi, aks holda
`/v1/images/generations`. O'lcham `WIDTHxHEIGHT` (16 ga karrali), sifat: low…max.
"""
from __future__ import annotations

import base64

import httpx

from .. import models
from ..config import get_settings
from . import usage

FALLBACK_SIZES = {"1:1": "1024x1024", "9:16": "1024x1536", "16:9": "1536x1024"}


def size_for(spec: models.ModelSpec | None, aspect_ratio: str) -> str:
    """So'rovdagi o'lcham. Narx taxmini ham shu o'lcham bo'yicha (reestr jadvalida bo'lmasa — noma'lum)."""
    sizes = (spec.extra.get("sizes") if spec else None) or FALLBACK_SIZES
    return sizes.get(aspect_ratio, "1024x1024")


def build_request(spec: models.ModelSpec, prompt: str, *, aspect_ratio: str = "1:1", n: int = 1,
                  quality: str = "medium") -> dict:
    return {"model": spec.id, "prompt": prompt, "n": max(1, min(4, n)), "size": size_for(spec, aspect_ratio),
            "quality": quality}


def generate(prompt: str, *, aspect_ratio: str = "1:1", n: int = 1, quality: str = "medium",
             refs: list[bytes] | None = None) -> list[bytes]:
    s = get_settings()
    if not s.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY sozlanmagan")
    spec = models.require("image.openai")
    body = build_request(spec, prompt, aspect_ratio=aspect_ratio, n=n, quality=quality)
    auth = {"Authorization": f"Bearer {s.openai_api_key}"}
    if refs and spec.extra.get("edits"):
        files = [("image[]", (f"ref{i}.png", r, "image/png")) for i, r in enumerate(refs[:8])]
        data = {k: str(v) for k, v in body.items()}
        resp = httpx.post("https://api.openai.com/v1/images/edits", headers=auth, data=data, files=files, timeout=300)
    else:
        resp = httpx.post("https://api.openai.com/v1/images/generations", headers=auth, json=body, timeout=300)
    if resp.status_code >= 400:
        models.check_response("image.openai", spec.id, resp.status_code, resp.text)
        raise RuntimeError(f"OpenAI xatosi {resp.status_code}: {resp.text[:400]}")
    out = [base64.b64decode(item["b64_json"]) for item in resp.json()["data"]]
    usage.record("openai", spec.id, images=len(out), quality=quality, size=body["size"])
    return out
