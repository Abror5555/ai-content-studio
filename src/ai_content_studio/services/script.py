"""Ssenariy, promptlar va metama'lumotlar (rejissyor qismi).

Rejissyor modelni foydalanuvchi tanlaydi: Claude, ChatGPT yoki Gemini.
Kalit kiritilmagan bo'lsa, demo (test) natija qaytariladi, ilova xato bermaydi.
Hech bir matn modeli rasm yoki video chizmaydi: ular promptlarni yozadi,
rasmni Gemini/OpenAI, videoni Veo/Seedance yaratadi.
"""
from __future__ import annotations

from .. import estimates
from ..languages import language_name
from . import demo, llm

TRANSITIONS = ["cut", "fade", "dissolve", "slideleft", "wipeleft"]


def _obj(props: dict, required: list[str] | None = None) -> dict:
    return {"type": "object", "properties": props, "required": required or list(props), "additionalProperties": False}


STR = {"type": "string"}

ENHANCE_SCHEMA = _obj({"prompt": STR, "negative": STR, "caption": STR})

SCRIPT_SCHEMA = _obj({
    "title": STR,
    "logline": STR,
    "description": STR,
    "tags": {"type": "array", "items": STR},
    "style_guide": STR,
    "characters": {"type": "array", "items": _obj({"name": STR, "description": STR})},
    "scenes": {"type": "array", "items": _obj({
        "index": {"type": "integer"},
        "duration_seconds": {"type": "integer"},
        "location": STR,
        "image_prompt": STR,
        "video_prompt": STR,
        "narration": STR,
        "on_screen_text": STR,
        "mood": STR,
        "transition": {"type": "string", "enum": TRANSITIONS},
        "characters": {"type": "array", "items": STR},
    })},
})

META_SCHEMA = _obj({"title": STR, "description": STR, "tags": {"type": "array", "items": STR}, "instagram_caption": STR})

AUDIENCES = {
    "kids": "children aged 4-10: kind, safe, simple words, gentle humour, clear moral, no scary or violent moments",
    "family": "the whole family: warm, funny, understandable for children and interesting for adults",
    "adults": "adults: rich story, emotional depth, mature themes handled tastefully (no explicit content)",
}


def _call(provider: str, system: str, user: str, schema: dict, *, effort: str, max_tokens: int, fallback):
    """Kalit bo'lmasa demo natija qaytaradi; boshqa xatolar yuqoriga uzatiladi."""
    try:
        data = llm.generate_json(provider, system, user, schema, effort=effort, max_tokens=max_tokens)
        data["demo"] = False
        return data
    except llm.NotConfigured:
        data = fallback()
        data["demo"] = True
        return data


def _enhance_prompts(idea: str, target: str, content_language: str, style: str) -> tuple[str, str]:
    lang = language_name(content_language)
    system = (
        "You are a senior prompt engineer for image and video generation models "
        "(OpenAI GPT-Image, Gemini Nano Banana, Gemini Omni, Seedance). Turn the user's idea into one rich, "
        "concrete prompt in English: subject, setting, composition, lighting, camera, mood, style. "
        "For video, describe one continuous shot with camera motion. "
        "Any text that must appear on screen or be spoken stays in the content language. "
        f"Write `caption` in {lang}."
    )
    user = f"Target: {target}\nStyle: {style or 'free'}\nContent language: {lang}\nIdea: {idea}"
    return system, user


def enhance_prompt(idea: str, *, target: str, content_language: str, style: str = "", provider: str = "claude") -> dict:
    system, user = _enhance_prompts(idea, target, content_language, style)
    return _call(provider, system, user, ENHANCE_SCHEMA, effort="low", max_tokens=4000,
                 fallback=lambda: demo.enhance(idea, style))


def estimate_enhance(idea: str, *, target: str, content_language: str, style: str = "",
                     provider: str = "claude") -> estimates.Item:
    system, user = _enhance_prompts(idea, target, content_language, style)
    return estimates.text("enhance", "Promptni boyitish", provider, input_chars=len(system) + len(user),
                          output_tokens=600)


def _script_prompts(topic: str, fmt: str, target_seconds: int, content_language: str, audience: str, genre: str,
                    style: str, max_scene_seconds: int) -> tuple[str, str, int, int]:
    """(system, user, max_tokens, taxminiy sahnalar soni)."""
    lang = language_name(content_language)
    aspect = "9:16 vertical (Shorts/Reels)" if fmt == "short" else "16:9 horizontal (YouTube, TV)"
    min_scene = 4
    approx = max(3, round(target_seconds / max(6, (min_scene + max_scene_seconds) / 2)))
    system = (
        "You are an award-winning screenwriter and animation director. Write a complete, engaging "
        "story for a narrated animated film that will be produced automatically: each scene becomes one "
        "generated image or short video clip, a narrator voice reads the scene's narration, and the scenes "
        "are edited together.\n"
        "Rules:\n"
        f"- Audience: {AUDIENCES.get(audience, AUDIENCES['family'])}.\n"
        "- Strong story arc: hook in the first scene, rising tension, climax, satisfying ending.\n"
        "- `style_guide`: one English paragraph that fixes the visual style, palette, lighting and rendering, "
        "so all scenes look like one film.\n"
        "- `characters`: every recurring character with a precise English visual description "
        "(age, body, face, hair, clothes, colours) to keep them identical in every scene.\n"
        "- `image_prompt` (English): a self-contained prompt for one key frame: repeat the relevant character "
        "descriptions and the style guide keywords; describe composition, camera angle, lighting, emotion. "
        "No text, letters or logos in the image.\n"
        "- `video_prompt` (English): the same moment as a single continuous shot with motion and camera movement. "
        "It continues from the key frame (the image becomes the first video frame).\n"
        "- `characters` in each scene: names of the characters visible in that scene, spelled exactly as in the "
        "top-level `characters` list (empty if none).\n"
        f"- `narration`: written in {lang}, natural spoken language for a voice actor, short sentences; it must "
        "be readable aloud within the scene duration (about 2.3 words per second).\n"
        f"- `on_screen_text`: optional short caption in {lang}, usually empty.\n"
        f"- `duration_seconds`: between {min_scene} and {max_scene_seconds}.\n"
        f"- title, logline, description and tags are written in {lang}; description is for YouTube.\n"
        "- Mostly 'cut' transitions, 'dissolve' or 'fade' for time jumps."
    )
    user = (
        f"Idea: {topic}\nGenre: {genre or 'any that fits'}\nVisual style: {style or 'choose the best for the audience'}\n"
        f"Format: {aspect}\nTarget length: about {target_seconds} seconds (~{approx} scenes)\n"
        f"Content language: {lang}"
    )
    max_tokens = min(64000, 6000 + approx * 450)
    return system, user, max_tokens, approx


def estimate_script(topic: str, *, provider: str = "claude", fmt: str = "long", target_seconds: int = 120,
                    content_language: str = "uz", audience: str = "family", genre: str = "", style: str = "",
                    max_scene_seconds: int = 12) -> estimates.Item:
    system, user, max_tokens, approx = _script_prompts(topic, fmt, target_seconds, content_language, audience,
                                                       genre, style, max_scene_seconds)
    return estimates.text("script", f"Ssenariy (~{approx} sahna)", provider, input_chars=len(system) + len(user),
                          output_tokens=min(max_tokens, 1500 + 450 * approx))


def write_script(topic: str, *, provider: str = "claude", fmt: str = "long", target_seconds: int = 120,
                 content_language: str = "uz", audience: str = "family", genre: str = "", style: str = "",
                 max_scene_seconds: int = 12) -> dict:
    """Mavzudan to'liq ssenariy: personajlar, uslub qo'llanmasi va sahnalar.

    Har bir sahnada rasm prompti (ingliz tilida), video prompt (ingliz tilida) va
    kontent tilidagi diktor matni bo'ladi.
    """
    min_scene = 4
    system, user, max_tokens, approx = _script_prompts(topic, fmt, target_seconds, content_language, audience,
                                                       genre, style, max_scene_seconds)
    plan = _call(provider, system, user, SCRIPT_SCHEMA, effort="medium", max_tokens=max_tokens,
                 fallback=lambda: demo.script(topic, content_language=content_language, fmt=fmt,
                                              target_seconds=target_seconds, audience=audience))
    known = {c.get("name", "").strip().lower(): c.get("name", "").strip() for c in plan.get("characters", [])}
    for i, scene in enumerate(plan["scenes"]):
        scene["index"] = i
        names = [known.get(str(n).strip().lower()) for n in scene.get("characters") or []]
        scene["characters"] = list(dict.fromkeys(n for n in names if n))
        scene["duration_seconds"] = max(min_scene, min(max_scene_seconds, int(scene.get("duration_seconds") or 6)))
        if scene.get("transition") not in TRANSITIONS:
            scene["transition"] = "cut"
    plan.update(format=fmt, content_language=content_language, provider=provider)
    return plan


def _metadata_prompts(summary: str, content_language: str, platform: str) -> tuple[str, str]:
    lang = language_name(content_language)
    system = (
        "You write YouTube and Instagram metadata that is honest, clear and searchable. "
        "YouTube title max 100 characters, description 2-4 short paragraphs, 5-12 tags. "
        "Instagram caption up to 5 hashtags at the end. No clickbait claims. "
        f"Write everything in {lang}."
    )
    user = f"Platform: {platform}\nVideo summary: {summary}"
    return system, user


def estimate_metadata(summary: str, *, content_language: str, platform: str, provider: str = "claude") -> estimates.Item:
    system, user = _metadata_prompts(summary, content_language, platform)
    return estimates.text("metadata", "Sarlavha va tavsif", provider, input_chars=len(system) + len(user),
                          output_tokens=800)


def write_metadata(summary: str, *, content_language: str, platform: str, provider: str = "claude") -> dict:
    system, user = _metadata_prompts(summary, content_language, platform)
    data = _call(provider, system, user, META_SCHEMA, effort="low", max_tokens=4000,
                 fallback=lambda: demo.metadata(summary))
    data["title"] = data["title"][:100]
    return data
