"""Ovoz (TTS): sahna matnini diktor ovoziga aylantirish.

Provayderlar: OpenAI (gpt-4o-mini-tts) va Gemini TTS. Kalit bo'lmasa demo
rejimda matn uzunligiga mos jim audio qaytariladi.
"""
from __future__ import annotations

import base64
import subprocess
import tempfile
from pathlib import Path

import httpx

from ..config import get_settings
from . import demo

VOICES = {
    "openai": ["alloy", "ash", "ballad", "coral", "echo", "fable", "nova", "onyx", "sage", "shimmer", "verse"],
    "gemini": ["Kore", "Puck", "Charon", "Fenrir", "Aoede", "Leda", "Orus", "Zephyr"],
}
DEFAULT_VOICE = {"openai": "fable", "gemini": "Kore"}


def _openai(text: str, voice: str, style: str) -> bytes:
    s = get_settings()
    body = {"model": s.openai_tts_model, "input": text, "voice": voice or DEFAULT_VOICE["openai"],
            "response_format": "mp3"}
    if style:
        body["instructions"] = style
    resp = httpx.post("https://api.openai.com/v1/audio/speech",
                      headers={"Authorization": f"Bearer {s.openai_api_key}"}, json=body, timeout=180)
    if resp.status_code >= 400:
        raise RuntimeError(f"OpenAI ovoz xatosi {resp.status_code}: {resp.text[:300]}")
    return resp.content


def _pcm_to_mp3(pcm: bytes, rate: int = 24000) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp) / "a.pcm", Path(tmp) / "a.mp3"
        src.write_bytes(pcm)
        proc = subprocess.run(["ffmpeg", "-y", "-f", "s16le", "-ar", str(rate), "-ac", "1", "-i", str(src),
                               "-c:a", "libmp3lame", "-b:a", "128k", str(out)], capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg xatosi: {proc.stderr[-400:]}")
        return out.read_bytes()


def _gemini(text: str, voice: str, style: str) -> bytes:
    s = get_settings()
    prompt = f"{style.strip()}: {text}" if style.strip() else text
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice or DEFAULT_VOICE["gemini"]}}},
        },
    }
    resp = httpx.post(f"https://generativelanguage.googleapis.com/v1beta/models/{s.gemini_tts_model}:generateContent",
                      headers={"x-goog-api-key": s.gemini_api_key, "Content-Type": "application/json"},
                      json=body, timeout=180)
    if resp.status_code >= 400:
        raise RuntimeError(f"Gemini ovoz xatosi {resp.status_code}: {resp.text[:300]}")
    for cand in resp.json().get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                mime = inline.get("mimeType", "")
                rate = 24000
                if "rate=" in mime:
                    try:
                        rate = int(mime.split("rate=")[1].split(";")[0])
                    except ValueError:
                        pass
                return _pcm_to_mp3(base64.b64decode(inline["data"]), rate)
    raise RuntimeError("Gemini ovoz qaytarmadi")


def synthesize(text: str, *, provider: str = "openai", voice: str = "", style: str = "") -> tuple[bytes, bool]:
    """(mp3 baytlari, demo) qaytaradi."""
    if not text.strip():
        raise ValueError("Ovoz uchun matn bo'sh")
    s = get_settings()
    if provider == "openai" and s.openai_api_key:
        return _openai(text, voice, style), False
    if provider == "gemini" and s.gemini_api_key:
        return _gemini(text, voice, style), False
    return demo.audio(text), True
