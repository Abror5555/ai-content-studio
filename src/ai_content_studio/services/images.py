"""Rasm provayderlari (Gemini, OpenAI) va demo zaxira."""
from __future__ import annotations

from ..config import get_settings
from . import demo, gemini, openai_images

IMAGE_PROVIDERS = ("gemini", "openai")


def generate(prompt: str, *, provider: str = "gemini", aspect_ratio: str = "1:1", n: int = 1,
             refs: list[bytes] | None = None) -> tuple[list[bytes], bool]:
    """(rasmlar, demo) qaytaradi. refs — qahramon namunalari (bir xil ko'rinish uchun)."""
    s = get_settings()
    if provider == "openai" and s.openai_api_key:
        return openai_images.generate(prompt, aspect_ratio=aspect_ratio, n=n, refs=refs), False
    if provider == "gemini" and s.gemini_api_key:
        out: list[bytes] = []
        for _ in range(n):
            out.extend(gemini.generate_image(prompt, aspect_ratio=aspect_ratio, refs=refs))
        return out, False
    return [demo.image(f"{prompt}#{i}", aspect_ratio) for i in range(n)], True
