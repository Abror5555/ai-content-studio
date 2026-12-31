from typing import Literal

from pydantic import BaseModel, Field

Aspect = Literal["1:1", "9:16", "16:9"]
TextProvider = Literal["claude", "openai", "gemini"]
ImageProvider = Literal["openai", "gemini"]
VoiceProvider = Literal["openai", "gemini"]
VideoProvider = Literal["omni", "seedance_flash", "seedance", "veo"]  # "veo" — eski nom, "omni" ga teng
Transition = Literal["cut", "fade", "dissolve", "slideleft", "wipeleft"]


class CostApproval(BaseModel):
    """Pullik so'rovlar uchun (estimates.py): dry_run — faqat taxmin; approved_usd — foydalanuvchi tasdiqlagan summa."""
    approved_usd: float | None = Field(None, ge=0)
    dry_run: bool = False


class EnhanceRequest(CostApproval):
    idea: str = Field(min_length=2, max_length=4000)
    target: Literal["image", "video"] = "image"
    content_language: str = "uz"
    style: str = ""
    provider: TextProvider = "claude"


class ImageRequest(CostApproval):
    prompt: str = Field(min_length=2, max_length=4000)
    provider: ImageProvider = "gemini"
    aspect_ratio: Aspect = "1:1"
    n: int = Field(1, ge=1, le=4)
    enhance: bool = False
    text_provider: TextProvider = "claude"
    content_language: str = "uz"
    style: str = ""


class VideoRequest(CostApproval):
    prompt: str = Field(min_length=2, max_length=4000)
    provider: VideoProvider = "omni"
    aspect_ratio: Literal["9:16", "16:9", "1:1"] = "9:16"
    duration_seconds: int = Field(8, ge=3, le=30)
    resolution: Literal["360p", "480p", "720p", "1080p", "4k"] = "720p"
    negative_prompt: str = ""
    enhance: bool = False
    text_provider: TextProvider = "claude"
    content_language: str = "uz"


class PlanRequest(CostApproval):
    topic: str = Field(min_length=2, max_length=4000)
    format: Literal["short", "long"] = "short"
    target_seconds: int = Field(30, ge=8, le=1800)
    content_language: str = "uz"
    style: str = ""
    provider: TextProvider = "claude"


class Scene(BaseModel):
    index: int = 0
    duration_seconds: int = Field(8, ge=4, le=30)
    video_prompt: str
    narration: str = ""
    on_screen_text: str = ""
    transition: str = "cut"


class GenerateScenesRequest(CostApproval):
    scenes: list[Scene]
    format: Literal["short", "long"] = "short"
    video_provider: VideoProvider = "omni"
    auto_render: bool = True
    burn_subtitles: bool = True
    music_asset_id: str | None = None


class MontageClip(BaseModel):
    asset_id: str
    duration: float | None = Field(None, gt=0, le=600)
    transition: Literal["cut", "fade", "dissolve", "slideleft", "wipeleft"] = "cut"
    caption: str = ""
    audio_asset_id: str | None = None


class MontageRequest(BaseModel):
    clips: list[MontageClip] = Field(min_length=1, max_length=200)
    format: Literal["short", "long", "square"] = "long"
    audio_asset_id: str | None = None
    audio_mode: Literal["music", "replace"] = "music"
    audio_volume: float = Field(0.35, ge=0, le=2)
    burn_subtitles: bool = False
    title: str = ""


class MetadataRequest(CostApproval):
    summary: str = Field(min_length=2, max_length=6000)
    content_language: str = "uz"
    platform: Literal["youtube", "instagram"] = "youtube"
    provider: TextProvider = "claude"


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


# --- Studiya (ssenariy -> sahnalar -> to'liq tayyorlash) ---

class ScriptRequest(CostApproval):
    topic: str = Field(min_length=2, max_length=6000)
    provider: TextProvider = "claude"
    format: Literal["short", "long"] = "long"
    target_seconds: int = Field(180, ge=15, le=1800)
    content_language: str = "uz"
    audience: Literal["kids", "family", "adults"] = "family"
    genre: str = Field("", max_length=200)
    style: str = Field("", max_length=500)
    max_scene_seconds: int = Field(10, ge=4, le=30)


class StudioScene(BaseModel):
    id: str | None = None
    duration_seconds: float = Field(6, ge=2, le=60)
    location: str = ""
    mood: str = ""
    image_prompt: str = ""
    video_prompt: str = ""
    narration: str = ""
    on_screen_text: str = ""
    transition: Transition = "cut"
    characters: list[str] = Field(default_factory=list, max_length=20)  # sahnadagi qahramonlar (nomi)
    image_asset_id: str | None = None
    audio_asset_id: str | None = None
    video_asset_id: str | None = None


class StudioCharacter(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    description: str = Field("", max_length=2000)
    ref_asset_id: str | None = None  # namuna rasm (yaratilgan yoki yuklangan)


class ProjectUpdate(BaseModel):
    title: str | None = Field(None, max_length=200)
    description: str | None = None
    style_guide: str | None = None
    characters: list[StudioCharacter] | None = Field(None, max_length=30)
    scenes: list[StudioScene] | None = Field(None, max_length=300)


class CharacterRefRequest(CostApproval):
    image_provider: ImageProvider = "gemini"


class SceneAction(CostApproval):
    image_provider: ImageProvider = "gemini"
    voice_provider: VoiceProvider = "gemini"
    voice: str = ""
    voice_style: str = ""
    video_provider: VideoProvider = "seedance_flash"
    resolution: Literal["360p", "480p", "720p", "1080p", "4k"] = "720p"
    image_to_video: bool = True  # sahna kadri videoning birinchi kadri bo'ladi (yo'q bo'lsa avval yaratiladi)


class ProduceRequest(CostApproval):
    mode: Literal["auto", "manual"] = "auto"
    image_provider: ImageProvider = "gemini"
    voice_provider: VoiceProvider | Literal["none"] = "gemini"
    voice: str = ""
    voice_style: str = ""
    video_provider: VideoProvider | Literal["none"] = "none"
    resolution: Literal["360p", "480p", "720p", "1080p", "4k"] = "720p"
    burn_subtitles: bool = True
    music_asset_id: str | None = None
    music_volume: float = Field(0.18, ge=0, le=1)
    regenerate: bool = False
    image_to_video: bool = True
    character_refs: bool = True  # namunasi yo'q qahramonlar uchun avval namuna rasm yaratiladi


class SetupKeysRequest(BaseModel):
    keys: dict[str, str] = {}
    clear: list[str] = []
    onboarded: bool | None = None


class ModelSettingsUpdate(BaseModel):
    """Rol → model ID. Bo'sh qiymat — standartga qaytarish."""
    models: dict[str, str | None]
