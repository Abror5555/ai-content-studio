"""Ovoz (TTS): sahna matnini diktor ovoziga aylantirish.

Asosiy: Gemini 3.8 TTS (Interactions API). Matn so'zma-so'z o'qiladi, uslub `speech_metadata.style` da
beriladi (matn ichiga yozilgan ko'rsatma ovoz bilan o'qilib ketadi). Javob WAV (24 kHz) → mp3.
OpenAI TTS (gpt-4o-mini-tts) 2027-01-06 da yopiladi; undan keyin tanlansa tushunarli xato chiqadi.
Kalit bo'lmasa demo rejimda matn uzunligiga mos jim audio qaytariladi.
"""
from __future__ import annotations

import base64
import tempfile
from pathlib import Path

import httpx

from .. import models
from ..config import get_settings
from . import demo, ffmpeg_utils, gemini, usage

VOICES = {"gemini": models.GEMINI_VOICES, "openai": models.OPENAI_VOICES}
DEFAULT_VOICE = {"gemini": "Kore", "openai": "fable"}


def _to_mp3(audio: bytes, *, raw_pcm_rate: int | None = None) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "a.mp3"
        if raw_pcm_rate:
            src = Path(tmp) / "a.pcm"
            src.write_bytes(audio)
            args = ["-f", "s16le", "-ar", str(raw_pcm_rate), "-ac", "1", "-i", str(src)]
        else:
            src = Path(tmp) / "a.wav"
            src.write_bytes(audio)
            args = ["-i", str(src)]
        ffmpeg_utils.run([*args, "-c:a", "libmp3lame", "-b:a", "128k", str(out)])
        return out.read_bytes()


def _openai(text: str, voice: str, style: str) -> bytes:
    s = get_settings()
    spec = models.require("tts.openai")
    body = {"model": spec.id, "input": text, "voice": voice or DEFAULT_VOICE["openai"], "response_format": "mp3"}
    if style:
        body["instructions"] = style
    resp = httpx.post("https://api.openai.com/v1/audio/speech",
                      headers={"Authorization": f"Bearer {s.openai_api_key}"}, json=body, timeout=180)
    if resp.status_code >= 400:
        models.check_response("tts.openai", spec.id, resp.status_code, resp.text)
        raise RuntimeError(f"OpenAI ovoz xatosi {resp.status_code}: {resp.text[:300]}")
    usage.record("openai", spec.id, chars=len(text))
    return resp.content


def build_gemini_request(spec: models.ModelSpec, text: str, voice: str, style: str) -> dict:
    content: dict = {"type": "text", "text": text}
    if style.strip():
        content["annotations"] = [{"type": "speech_metadata", "style": style.strip()}]
    return {
        "model": spec.id,
        "input": [{"type": "user_input", "content": [content]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": voice or DEFAULT_VOICE["gemini"]}]},
    }


def _gemini(text: str, voice: str, style: str) -> bytes:
    spec = models.require("tts.gemini")
    body = build_gemini_request(spec, text, voice, style)
    resp = httpx.post(f"{gemini.BASE}/interactions", headers=gemini.headers(), json=body, timeout=240)
    if resp.status_code >= 400:
        models.check_response("tts.gemini", spec.id, resp.status_code, resp.text)
        raise RuntimeError(f"Gemini ovoz xatosi {resp.status_code}: {resp.text[:300]}")
    data = resp.json()
    for step in data.get("steps") or []:
        if step.get("type") != "model_output":
            continue
        for item in step.get("content") or []:
            if item.get("type") == "audio" and item.get("data"):
                raw = base64.b64decode(item["data"])
                mime = (item.get("mime_type") or "").lower()
                rate = None
                if raw[:4] != b"RIFF" and ("l16" in mime or "pcm" in mime):
                    rate = int(mime.split("rate=")[1].split(";")[0]) if "rate=" in mime else 24000
                mp3 = _to_mp3(raw, raw_pcm_rate=rate)
                usage.record("gemini", spec.id, chars=len(text),
                             audio_seconds=round(ffmpeg_utils.probe_duration_bytes(mp3, "mp3"), 2))
                return mp3
    raise RuntimeError("Gemini ovoz qaytarmadi")


def synthesize(text: str, *, provider: str = "gemini", voice: str = "", style: str = "") -> tuple[bytes, bool]:
    """(mp3 baytlari, demo) qaytaradi."""
    if not text.strip():
        raise ValueError("Ovoz uchun matn bo'sh")
    s = get_settings()
    if provider == "openai" and s.openai_api_key:
        return _openai(text, voice, style), False
    if provider == "gemini" and s.gemini_api_key:
        return _gemini(text, voice, style), False
    return demo.audio(text), True
