"""Narx hisobi: provayder sarfi (`services/usage.py`) → taxminiy dollar, reestrdagi narxlar bo'yicha.

Bu taxmin. Haqiqiy summa provayder kabinetida (UI buni ochiq yozadi).
"""
from __future__ import annotations

from . import models

# Video tokenlari uchun piksel o'lchamlari (16:9; 9:16 da piksel soni bir xil). BytePlus misollari (5 s, 16:9):
# Seedance 2.5 480p $0.514, 720p $1.156 — shu o'lchamlar bilan to'g'ri chiqadi. Jadvalda yo'q sifat — noma'lum.
RES_PIXELS = {"360p": (640, 360), "480p": (854, 480), "720p": (1280, 720), "1080p": (1920, 1080),
              "2k": (2560, 1440), "4k": (3840, 2160)}
CHARS_PER_TOKEN = 4.0


def _rate(table: dict | None, key: str | None) -> float | None:
    """Faqat aniq kalit. Jadvalda yo'q sifat/o'lcham uchun boshqasining narxi OLINMAYDI (None = noma'lum)."""
    if not table or not key or key not in table:
        return None
    return float(table[key])


def _image_size(entry: dict) -> str | None:
    """per_quality uchun o'lcham kaliti ("1024x1024"). Eski yozuvlar: shape="square" → 1024x1024."""
    size = entry.get("size")
    if size and "x" in str(size):
        return str(size)
    return "1024x1024" if entry.get("shape") == "square" else None


def usage_cost(entry: dict) -> tuple[float, bool]:
    """(usd, known). known=False — narx reestrda yo'q (0 deb olinadi, ilova tasdiq so'raydi)."""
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
            each = _rate(price["per_quality"].get(_image_size(entry) or ""), entry.get("quality"))
        else:
            each = _rate(price.get("per_image"), entry.get("size"))
        if each is None:
            return 0.0, False
        extra = (entry.get("input_tokens", 0) or 0) * price.get("input_per_m", 0) / 1e6
        return n * each + extra, True
    if kind == "audio":
        tin = (entry.get("chars", 0) or 0) / CHARS_PER_TOKEN
        tout = (entry.get("audio_seconds", 0) or 0) * price.get("tokens_per_second", 25)
        return tin * price["input_per_m"] / 1e6 + tout * price["output_per_m"] / 1e6, True
    if kind == "per_second":
        rate = _rate(price.get("per_second"), entry.get("resolution"))
        if rate is None:
            return 0.0, False
        return float(entry.get("seconds", 0) or 0) * rate, True
    if kind == "video_tokens":
        rate = _rate(price.get("per_m"), entry.get("resolution"))
        if rate is None:
            return 0.0, False
        tokens = entry.get("output_tokens") or 0
        if not tokens:
            pixels = RES_PIXELS.get(entry.get("resolution") or "")
            if not pixels:
                return 0.0, False
            w, h = pixels
            tokens = w * h * price.get("fps", 24) * float(entry.get("seconds", 0) or 0) / 1024
        return tokens * rate / 1e6, True
    return 0.0, False


def total(entries: list[dict]) -> float:
    return round(sum(usage_cost(e)[0] for e in entries), 6)
