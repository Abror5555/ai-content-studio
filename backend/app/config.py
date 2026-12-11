from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    anthropic_api_key: str = ""
    claude_model: str = "claude-opus-5-5"
    openai_api_key: str = ""
    openai_image_model: str = "gpt-image-1"
    gemini_api_key: str = ""
    gemini_image_model: str = "gemini-2.5-flash-image"
    veo_model: str = "veo-3.0-fast-generate-001"

    storage_dir: Path = Path("./storage")
    cors_origins: str = "http://localhost:3000,capacitor://localhost,http://localhost,https://localhost"
    public_base_url: str = ""
    app_access_token: str = ""

    youtube_client_id: str = ""
    youtube_client_secret: str = ""
    youtube_redirect_uri: str = "http://localhost:8000/api/youtube/callback"

    instagram_access_token: str = ""
    instagram_user_id: str = ""

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def providers(self) -> dict[str, bool]:
        return {
            "claude": bool(self.anthropic_api_key),
            "openai": bool(self.openai_api_key),
            "gemini": bool(self.gemini_api_key),
            "veo": bool(self.gemini_api_key),
            "youtube": bool(self.youtube_client_id and self.youtube_client_secret),
            "instagram": bool(self.instagram_access_token and self.instagram_user_id),
        }


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.storage_dir.mkdir(parents=True, exist_ok=True)
    return s
