"""Video provayderlar ro'yxati va yagona chaqiruv.

Yangi provayder qo'shish: PROVIDERS ga yozing va `generate` ichida ulang.
"""
from __future__ import annotations

from typing import Callable

from ..config import get_settings
from . import demo, gemini, seedance

PROVIDERS = {
    "veo": {"label": "Google Veo", "key": "gemini", "min": 4, "max": 8, "aspects": ["16:9", "9:16"],
            "note": "Google Gemini API"},
    "seedance_flash": {"label": "Seedance 2.5 Flash", "key": "seedance", "min": 4, "max": 30,
                       "aspects": ["16:9", "9:16", "1:1", "4:3", "3:4", "21:9"], "resolutions": ["480p", "720p"],
                       "note": "BytePlus: 480p ~$0.07/s, 720p ~$0.15/s"},
    "seedance": {"label": "Seedance 2.5", "key": "seedance", "min": 4, "max": 30,
                 "aspects": ["16:9", "9:16", "1:1", "4:3", "3:4", "21:9"], "resolutions": ["480p", "720p", "1080p"],
                 "note": "BytePlus: 720p ~$0.23/s, 1080p ~$0.57/s"},
}


def catalog() -> list[dict]:
    s = get_settings()
    return [{"id": k, **v, "configured": s.has_key(v["key"])} for k, v in PROVIDERS.items()]


def clamp_duration(provider: str, seconds: float) -> int:
    p = PROVIDERS.get(provider, PROVIDERS["veo"])
    sec = int(round(seconds))
    if provider == "veo":  # Veo faqat 4, 6 yoki 8 soniya
        return min((4, 6, 8), key=lambda d: abs(d - sec))
    return max(p["min"], min(p["max"], sec))


def generate(provider: str, prompt: str, *, aspect_ratio: str = "16:9", duration: float = 6,
             resolution: str = "720p", on_progress: Callable[[float, str], None] | None = None) -> tuple[bytes, bool]:
    """(mp4 baytlari, demo) qaytaradi."""
    if provider not in PROVIDERS:
        raise ValueError(f"Noma'lum video provayder: {provider}")
    dur = clamp_duration(provider, duration)
    if not get_settings().has_key(PROVIDERS[provider]["key"]):
        return demo.video(prompt, aspect_ratio, dur), True
    if provider == "veo":
        return gemini.generate_video(prompt, aspect_ratio=aspect_ratio, duration_seconds=dur, on_progress=on_progress), False
    variant = "flash" if provider == "seedance_flash" else "pro"
    return seedance.generate_video(prompt, variant=variant, aspect_ratio=aspect_ratio, duration=dur,
                                   resolution=resolution, on_progress=on_progress), False
