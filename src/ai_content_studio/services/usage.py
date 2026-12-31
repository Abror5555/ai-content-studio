"""Pullik so'rovlar sarfini yig'ish (narx hisobi uchun).

Provayder har muvaffaqiyatli so'rovdan keyin `record(...)` chaqiradi. Vazifa/qadam `collect()` bilan
yig'uvchini ochadi va natijani narx jadvaliga yozadi. Yig'uvchi ochilmagan bo'lsa, yozuv tashlab yuboriladi.
Oqimlar (threads) o'rtasida o'tmaydi: har vazifa o'z oqimida o'z yig'uvchisini ochadi.
"""
from __future__ import annotations

import contextvars
from contextlib import contextmanager
from typing import Iterator

_current: contextvars.ContextVar[list | None] = contextvars.ContextVar("acs_usage", default=None)


def record(provider: str, model: str, **quantities) -> None:
    """quantities: input_tokens, output_tokens, images, seconds, resolution, size, quality, audio_seconds, chars."""
    bucket = _current.get()
    if bucket is not None:
        bucket.append({"provider": provider, "model": model, **quantities})


@contextmanager
def collect() -> Iterator[list]:
    bucket: list = []
    token = _current.set(bucket)
    try:
        yield bucket
    finally:
        _current.reset(token)
