from typing import Literal

from pydantic import BaseModel, Field

Aspect = Literal["1:1", "9:16", "16:9"]


class EnhanceRequest(BaseModel):
    idea: str = Field(min_length=2, max_length=4000)
    target: Literal["image", "video"] = "image"
    content_language: str = "uz"
    style: str = ""


class ImageRequest(BaseModel):
    prompt: str = Field(min_length=2, max_length=4000)
    provider: Literal["openai", "gemini"] = "gemini"
    aspect_ratio: Aspect = "1:1"
    n: int = Field(1, ge=1, le=4)
    enhance: bool = False
    content_language: str = "uz"
    style: str = ""


class VideoRequest(BaseModel):
    prompt: str = Field(min_length=2, max_length=4000)
    aspect_ratio: Literal["9:16", "16:9"] = "9:16"
    duration_seconds: int = Field(8, ge=4, le=8)
    negative_prompt: str = ""
    enhance: bool = False
    content_language: str = "uz"


class PlanRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=4000)
    format: Literal["short", "long"] = "short"
    target_seconds: int = Field(30, ge=8, le=600)
    content_language: str = "uz"
    style: str = ""


class Scene(BaseModel):
    index: int = 0
    duration_seconds: int = Field(8, ge=4, le=8)
    video_prompt: str
    narration: str = ""
    on_screen_text: str = ""
    transition: str = "cut"


class GenerateScenesRequest(BaseModel):
    scenes: list[Scene]
    format: Literal["short", "long"] = "short"
    auto_render: bool = True
    burn_subtitles: bool = True
    music_asset_id: str | None = None


class MontageClip(BaseModel):
    asset_id: str
    duration: float | None = Field(None, gt=0, le=600)
    transition: Literal["cut", "fade", "dissolve", "slideleft", "wipeleft"] = "cut"
    caption: str = ""


class MontageRequest(BaseModel):
    clips: list[MontageClip] = Field(min_length=1, max_length=200)
    format: Literal["short", "long", "square"] = "long"
    audio_asset_id: str | None = None
    audio_mode: Literal["music", "replace"] = "music"
    audio_volume: float = Field(0.35, ge=0, le=2)
    burn_subtitles: bool = False
    title: str = ""


class MetadataRequest(BaseModel):
    summary: str = Field(min_length=2, max_length=6000)
    content_language: str = "uz"
    platform: Literal["youtube", "instagram"] = "youtube"


class YouTubeUploadRequest(BaseModel):
    asset_id: str
    title: str = Field(min_length=1, max_length=100)
    description: str = ""
    tags: list[str] = []
    privacy: Literal["private", "unlisted", "public"] = "private"
    shorts: bool = False
    content_language: str = ""
    made_for_kids: bool = False


class InstagramPublishRequest(BaseModel):
    asset_id: str
    caption: str = ""
