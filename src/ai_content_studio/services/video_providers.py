"""Video provayderlar ro'yxati va yagona chaqiruv.

Provayderlar: Gemini Omni (`omni`; eski nomi `veo`), Seedance Flash, Seedance. Model nomlari `models.py` da.
"""
from __future__ import annotations

from typing import Callable

from .. import models
from ..config import get_settings
from . import demo, omni, seedance

PROVIDERS = {
    "omni": {"role": "video.omni", "key": "gemini", "note": "Google Gemini API"},
    "seedance_flash": {"role": "video.seedance_flash", "key": "seedance", "note": "BytePlus ModelArk"},
    "seedance": {"role": "video.seedance", "key": "seedance", "note": "BytePlus ModelArk"},
}
ALIASES = {"veo": "omni"}  # v0.2 loyihalari va eski veb bilan moslik


def normalize(provider: str) -> str:
    return ALIASES.get(provider, provider)


def _spec(provider: str) -> models.ModelSpec:
    role = PROVIDERS[provider]["role"]
    mid = models.resolve(role)
    return models.get(mid) or models.ModelSpec(mid, role, mid)


def catalog() -> list[dict]:
    s = get_settings()
    out = []
    for pid, p in PROVIDERS.items():
        spec = _spec(pid)
        out.append({"id": pid, "label": spec.label, "model": spec.id, "key": p["key"],
                    "min": int(spec.extra.get("min", 4)), "max": int(spec.extra.get("max", 10)),
                    "aspects": spec.extra.get("aspects", ["16:9", "9:16"]),
                    "resolutions": spec.extra.get("resolutions", ["720p"]),
                    "note": spec.price.get("note") or p["note"], "configured": s.has_key(p["key"]),
                    "available": not spec.is_shut_down()})
    return out


def clamp_duration(provider: str, seconds: float) -> int:
    spec = _spec(normalize(provider))
    lo, hi = int(spec.extra.get("min", 4)), int(spec.extra.get("max", 10))
    return max(lo, min(hi, int(round(seconds))))


def generate(provider: str, prompt: str, *, aspect_ratio: str = "16:9", duration: float = 6,
             resolution: str = "720p", first_frame: bytes | None = None, refs: list[bytes] | None = None,
             on_progress: Callable[[float, str], None] | None = None,
             on_submitted: Callable[[str], None] | None = None, task_id: str | None = None) -> tuple[bytes, bool]:
    """(mp4 baytlari, demo) qaytaradi."""
    provider = normalize(provider)
    if provider not in PROVIDERS:
        raise ValueError(f"Noma'lum video provayder: {provider}")
    dur = clamp_duration(provider, duration)
    if not get_settings().has_key(PROVIDERS[provider]["key"]):
        return demo.video(prompt, aspect_ratio, dur), True
    if provider == "omni":
        return omni.generate_video(prompt, aspect_ratio=aspect_ratio, duration_seconds=dur, resolution=resolution,
                                   first_frame=first_frame, refs=refs, on_progress=on_progress), False
    variant = "flash" if provider == "seedance_flash" else "pro"
    return seedance.generate_video(prompt, variant=variant, aspect_ratio=aspect_ratio, duration=dur,
                                   resolution=resolution, first_frame=first_frame, on_progress=on_progress,
                                   on_submitted=on_submitted, task_id=task_id), False
