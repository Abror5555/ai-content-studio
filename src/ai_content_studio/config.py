"""Ilova sozlamalari.

Qiymatlar ikki joydan olinadi:
1. ma'lumotlar papkasidagi `.env` fayli (yoki muhit o'zgaruvchilari), qarang `paths.py`;
2. `<ma'lumotlar papkasi>/secrets.json` — ilovaning birinchi ochilishida (onboarding) yoki
   Sozlamalar sahifasida kiritilgan API kalitlari. Bu fayl faqat backend'da
   turadi, kalitlar hech qachon frontendga qaytarilmaydi.
Ikkinchisi birinchisidan ustun.
"""
from __future__ import annotations

import json
import os
import threading
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from . import paths

# Onboarding/Sozlamalar orqali o'zgartirish mumkin bo'lgan maydonlar
SECRET_FIELDS = (
    "anthropic_api_key", "openai_api_key", "gemini_api_key", "byteplus_api_key",
    "youtube_client_id", "youtube_client_secret", "instagram_access_token", "instagram_user_id",
)
_lock = threading.Lock()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file_encoding="utf-8", extra="ignore")

    # --- AI provayderlar ---
    anthropic_api_key: str = ""
    claude_model: str = "claude-opus-5-5"
    openai_api_key: str = ""
    openai_text_model: str = "gpt-5"
    openai_image_model: str = "gpt-image-1"
    openai_tts_model: str = "gpt-4o-mini-tts"
    gemini_api_key: str = ""
    gemini_text_model: str = "gemini-2.5-flash"
    gemini_image_model: str = "gemini-2.5-flash-image"
    gemini_tts_model: str = "gemini-2.5-flash-preview-tts"
    veo_model: str = "veo-3.0-fast-generate-001"

    # --- Seedance (BytePlus ModelArk, rasmiy API) ---
    byteplus_api_key: str = ""
    byteplus_base_url: str = "https://ark.ap-southeast.bytepluses.com/api/v3"
    seedance_flash_model: str = "dreamina-seedance-2-5-flash-261115"
    seedance_model: str = "dreamina-seedance-2-5-260628"

    # Ma'lumotlar papkasi (v0.2 dagi `storage/`): assets/, projects/, secrets.json, ...
    storage_dir: Path = Field(default_factory=paths.data_dir)
    cors_origins: str = "http://localhost:3000,capacitor://localhost,http://localhost,https://localhost"
    public_base_url: str = ""
    app_access_token: str = ""

    youtube_client_id: str = ""
    youtube_client_secret: str = ""
    # Bo'sh bo'lsa: http://localhost:<port>/api/youtube/callback (port — ilova ishlayotgan port)
    youtube_redirect_uri: str = ""

    instagram_access_token: str = ""
    instagram_user_id: str = ""

    # Onboarding tugaganini bildiradi (secrets.json'da saqlanadi)
    onboarded: bool = False

    @property
    def youtube_redirect(self) -> str:
        if self.youtube_redirect_uri:
            return self.youtube_redirect_uri
        port = os.environ.get("ACS_PORT", "8000")
        return f"http://localhost:{port}/api/youtube/callback"

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def providers(self) -> dict[str, bool]:
        return {
            "claude": bool(self.anthropic_api_key),
            "openai": bool(self.openai_api_key),
            "gemini": bool(self.gemini_api_key),
            "veo": bool(self.gemini_api_key),
            "seedance": bool(self.byteplus_api_key),
            "youtube": bool(self.youtube_client_id and self.youtube_client_secret),
            "instagram": bool(self.instagram_access_token and self.instagram_user_id),
        }

    def has_key(self, provider: str) -> bool:
        return self.providers().get(provider, False)


def secrets_path(storage_dir: Path | None = None) -> Path:
    base = storage_dir or Settings().storage_dir
    return Path(base) / "secrets.json"


def read_secrets(storage_dir: Path | None = None) -> dict:
    p = secrets_path(storage_dir)
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_secrets(values: dict, *, clear: list[str] | None = None, onboarded: bool | None = None) -> None:
    """Kalitlarni secrets.json'ga yozadi. Bo'sh qiymat — o'zgarishsiz, `clear` — o'chirish."""
    s = get_settings()
    with _lock:
        data = read_secrets(s.storage_dir)
        for k, v in values.items():
            if k in SECRET_FIELDS and isinstance(v, str) and v.strip():
                data[k] = v.strip()
        for k in clear or []:
            if k in SECRET_FIELDS:
                data.pop(k, None)
        if onboarded is not None:
            data["onboarded"] = onboarded
        p = secrets_path(s.storage_dir)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        tmp.replace(p)
    get_settings.cache_clear()


@lru_cache
def get_settings() -> Settings:
    s = Settings(_env_file=paths.env_file())
    s.storage_dir.mkdir(parents=True, exist_ok=True)
    for k, v in read_secrets(s.storage_dir).items():
        if k in SECRET_FIELDS and v:
            setattr(s, k, v)
        elif k == "onboarded":
            s.onboarded = bool(v)
    return s
