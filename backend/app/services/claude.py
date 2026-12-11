"""Claude: promptlarni yaxshilash, uzun videoni sahnalarga rejalashtirish va
YouTube/Instagram uchun sarlavha, tavsif va teglarni yozish.

Claude rasm yoki video chizmaydi: u rejalashtiradi va promptlarni yozadi,
rasmni OpenAI/Gemini, videoni Veo yaratadi.
"""
from __future__ import annotations

import json
from typing import Any

import anthropic

from ..config import get_settings
from ..languages import language_name


class ClaudeNotConfigured(RuntimeError):
    pass


def _client() -> anthropic.Anthropic:
    key = get_settings().anthropic_api_key
    if not key:
        raise ClaudeNotConfigured("ANTHROPIC_API_KEY sozlanmagan")
    return anthropic.Anthropic(api_key=key)


def _structured(system: str, user: str, schema: dict[str, Any], *, effort: str = "medium") -> dict:
    """JSON sxemaga mos javob qaytaradi. Rad etilsa, server avtomatik zaxira modelga o'tadi."""
    s = get_settings()
    response = _client().beta.messages.create(
        model=s.claude_model,
        max_tokens=16000,
        system=system,
        messages=[{"role": "user", "content": user}],
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude bu so'rovni bajarmadi (refusal). Mavzuni o'zgartirib ko'ring.")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("Claude javobi juda uzun bo'lib ketdi. Sahnalar sonini kamaytiring.")
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)


ENHANCE_SCHEMA = {
    "type": "object",
    "properties": {
        "prompt": {"type": "string", "description": "Generator uchun batafsil prompt (ingliz tilida)"},
        "negative": {"type": "string"},
        "caption": {"type": "string", "description": "Kontent tilidagi qisqa izoh"},
    },
    "required": ["prompt", "negative", "caption"],
    "additionalProperties": False,
}


def enhance_prompt(idea: str, *, target: str, content_language: str, style: str = "") -> dict:
    """target: 'image' yoki 'video'."""
    lang = language_name(content_language)
    system = (
        "You are a senior prompt engineer for image and video generation models "
        "(gpt-image-1, Gemini image, Google Veo). Turn the user's idea into one rich, "
        "concrete prompt in English: subject, setting, composition, lighting, camera, mood, style. "
        "For video, describe a single continuous shot of 4-8 seconds with camera motion. "
        "Any text that must appear on screen or be spoken stays in the content language. "
        f"Write `caption` in {lang}."
    )
    user = f"Target: {target}\nStyle: {style or 'free'}\nContent language: {lang}\nIdea: {idea}"
    return _structured(system, user, ENHANCE_SCHEMA, effort="low")


PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "description": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
        "scenes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "duration_seconds": {"type": "integer"},
                    "video_prompt": {"type": "string"},
                    "narration": {"type": "string"},
                    "on_screen_text": {"type": "string"},
                    "transition": {"type": "string", "enum": ["cut", "fade", "dissolve", "slideleft", "wipeleft"]},
                },
                "required": ["index", "duration_seconds", "video_prompt", "narration", "on_screen_text", "transition"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["title", "description", "tags", "scenes"],
    "additionalProperties": False,
}


def plan_video(topic: str, *, content_language: str, target_seconds: int, fmt: str, style: str = "") -> dict:
    """Mavzudan sahnalar rejasini tuzadi. fmt: 'short' (9:16) yoki 'long' (16:9)."""
    lang = language_name(content_language)
    aspect = "9:16 vertical (YouTube Shorts / Instagram Reels)" if fmt == "short" else "16:9 horizontal (YouTube)"
    system = (
        "You are an experienced YouTube video director and editor. Plan a video as a sequence of "
        "short generated clips (each 4-8 seconds, Google Veo limit) that will be stitched together. "
        "Keep characters, colors and setting consistent between scenes by repeating key visual details "
        "in every video_prompt. video_prompt is in English. narration, on_screen_text, title, "
        f"description and tags are written in {lang}. narration of a scene must be readable aloud "
        "within its duration. Use 'cut' for most transitions."
    )
    user = (
        f"Topic: {topic}\nFormat: {aspect}\nTarget total length: about {target_seconds} seconds\n"
        f"Style: {style or 'cinematic, clean'}\nContent language: {lang}"
    )
    plan = _structured(system, user, PLAN_SCHEMA, effort="medium")
    for i, scene in enumerate(plan["scenes"]):
        scene["index"] = i
        scene["duration_seconds"] = max(4, min(8, int(scene["duration_seconds"])))
    plan["format"] = fmt
    plan["content_language"] = content_language
    return plan


META_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "description": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
        "instagram_caption": {"type": "string"},
    },
    "required": ["title", "description", "tags", "instagram_caption"],
    "additionalProperties": False,
}


def write_metadata(summary: str, *, content_language: str, platform: str) -> dict:
    lang = language_name(content_language)
    system = (
        "You write YouTube and Instagram metadata that is honest, clear and searchable. "
        "YouTube title max 100 characters, description 2-4 short paragraphs, 5-12 tags. "
        "Instagram caption up to 5 hashtags at the end. No clickbait claims. "
        f"Write everything in {lang}."
    )
    user = f"Platform: {platform}\nVideo summary: {summary}"
    data = _structured(system, user, META_SCHEMA, effort="low")
    data["title"] = data["title"][:100]
    return data
