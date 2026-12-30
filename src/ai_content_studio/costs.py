"""Narx hisobi: provayder sarfi (`services/usage.py`) → taxminiy dollar, reestrdagi narxlar bo'yicha.

Bu taxmin. Haqiqiy summa provayder kabinetida (UI buni ochiq yozadi).
"""
from __future__ import annotations

from . import models

# Video tokenlari uchun piksel o'lchamlari (16:9; 9:16 da piksel soni bir xil)
RES_PIXELS = {"360p": (640, 360), "480p": (854, 480), "720p": (1280, 720), "1080p": (1920, 1080),
              "2k": (2560, 1440), "4k": (3840, 2160)}
CHARS_PER_TOKEN = 4.0


def _rate(table: dict, key: str | None, fallback: str = "720p") -> float | None:
    if not table:
        return None
    if key and key in table:
        return float(table[key])
    if fallback in table:
        return float(table[fallback])
    return float(next(iter(table.values())))


def usage_cost(entry: dict) -> tuple[float, bool]:
    """(usd, known). known=False — narx reestrda yo'q (0 deb olinadi)."""
    spec = models.get(entry.get("model", ""))
    price = spec.price if spec else {}
    kind = price.get("kind")
    if not kind:
        return 0.0, False
    if kind == "tokens":
        usd = (entry.get("input_tokens", 0) or 0) * price["input_per_m"] / 1e6 + \
              (entry.get("output_tokens", 0) or 0) * price["output_per_m"] / 1e6
        return usd, True
    if kind == "per_image":
        n = int(entry.get("images", 1) or 1)
        if "per_quality" in price:
            shape = price["per_quality"].get(entry.get("shape") or "square") or price["per_quality"]["square"]
            each = _rate(shape, entry.get("quality"), "medium") or 0.0
        else:
            each = _rate(price.get("per_image", {}), entry.get("size"), "1K") or 0.0
        extra = (entry.get("input_tokens", 0) or 0) * price.get("input_per_m", 0) / 1e6
        return n * each + extra, True
    if kind == "audio":
        tin = (entry.get("chars", 0) or 0) / CHARS_PER_TOKEN
        tout = (entry.get("audio_seconds", 0) or 0) * price.get("tokens_per_second", 25)
        return tin * price["input_per_m"] / 1e6 + tout * price["output_per_m"] / 1e6, True
    if kind == "per_second":
        rate = _rate(price.get("per_second", {}), entry.get("resolution")) or 0.0
        return float(entry.get("seconds", 0) or 0) * rate, True
    if kind == "video_tokens":
        rate = _rate(price.get("per_m", {}), entry.get("resolution")) or 0.0
        tokens = entry.get("output_tokens") or 0
        if not tokens:
            w, h = RES_PIXELS.get(entry.get("resolution") or "720p", RES_PIXELS["720p"])
            tokens = w * h * price.get("fps", 24) * float(entry.get("seconds", 0) or 0) / 1024
        return tokens * rate / 1e6, True
    return 0.0, False


def total(entries: list[dict]) -> float:
    return round(sum(usage_cost(e)[0] for e in entries), 6)
