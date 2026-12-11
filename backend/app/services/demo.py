"""Demo (test) rejimi: API kalitlari kiritilmaganda ilova xato bermasdan,
namunaviy natija qaytaradi. Rasmlar rangli fon, ovoz jimlik, video esa
rasmning sekin harakatlanuvchi klipi bo'ladi. Hech qanday pullik so'rov yuborilmaydi.
"""
from __future__ import annotations

import hashlib
import subprocess
import tempfile
from pathlib import Path

PALETTES = [
    ("0x7c5cff", "0x22d3ee"), ("0xf59e0b", "0xef4444"), ("0x22c55e", "0x0ea5e9"),
    ("0xec4899", "0x8b5cf6"), ("0x14b8a6", "0x6366f1"), ("0xf97316", "0xfacc15"),
]
SIZES = {"1:1": (1024, 1024), "9:16": (768, 1344), "16:9": (1344, 768)}

BEATS = {
    "uz": [
        "Bir bor ekan, bir yo'q ekan. Bugungi hikoyamiz shu haqda: {t}.",
        "Qahramonimiz kun boshida hech narsadan bexabar edi.",
        "Birdan kutilmagan voqea yuz berdi va hammasi o'zgarib ketdi.",
        "Do'stlar birga yo'l izlashdi, lekin oson bo'lmadi.",
        "Oxiri ular jasorat va mehr bilan muammoni yengishdi.",
        "Hikoyamiz shu yerda tugadi. Keyingi qismda yana ko'rishamiz!",
    ],
    "ru": [
        "Жили-были… Наша сегодняшняя история о том, как {t}.",
        "В начале дня наш герой ни о чём не подозревал.",
        "Вдруг случилось неожиданное, и всё изменилось.",
        "Друзья вместе искали выход, но это было непросто.",
        "В конце концов смелость и доброта помогли им победить.",
        "На этом наша история заканчивается. До встречи в новой серии!",
    ],
    "en": [
        "Once upon a time… Today's story is about {t}.",
        "At the start of the day, our hero suspected nothing.",
        "Suddenly something unexpected happened and everything changed.",
        "The friends searched for a way out together, but it wasn't easy.",
        "In the end, courage and kindness helped them win.",
        "That's the end of our story. See you in the next episode!",
    ],
}


def _seed(text: str) -> int:
    return int(hashlib.sha1(text.encode("utf-8")).hexdigest()[:8], 16)


def _run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg xatosi (demo): {proc.stderr[-600:]}")


def image(prompt: str, aspect_ratio: str = "1:1") -> bytes:
    w, h = SIZES.get(aspect_ratio, SIZES["1:1"])
    c0, c1 = PALETTES[_seed(prompt) % len(PALETTES)]
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "demo.png"
        _run(["ffmpeg", "-y", "-f", "lavfi", "-i",
              f"gradients=s={w}x{h}:c0={c0}:c1={c1}:x0=0:y0=0:x1={w}:y1={h}:nb_colors=2",
              "-vf", "vignette=PI/5", "-frames:v", "1", str(out)])
        return out.read_bytes()


def speech_seconds(text: str) -> float:
    words = max(1, len(text.split()))
    return round(max(2.0, words / 2.3), 2)


def audio(text: str) -> bytes:
    """Matn uzunligiga mos jim audio (mp3)."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "demo.mp3"
        _run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=channel_layout=mono:sample_rate=24000",
              "-t", str(speech_seconds(text)), "-c:a", "libmp3lame", "-b:a", "64k", str(out)])
        return out.read_bytes()


def video(prompt: str, aspect_ratio: str = "16:9", duration: int = 6) -> bytes:
    w, h = SIZES.get(aspect_ratio, SIZES["16:9"])
    with tempfile.TemporaryDirectory() as tmp:
        img = Path(tmp) / "f.png"
        img.write_bytes(image(prompt, aspect_ratio))
        out = Path(tmp) / "demo.mp4"
        frames = int(duration * 24)
        _run(["ffmpeg", "-y", "-loop", "1", "-i", str(img), "-vf",
              f"zoompan=z='min(zoom+0.0015,1.2)':d={frames}:s={w}x{h}:fps=24,format=yuv420p",
              "-t", str(duration), "-c:v", "libx264", "-preset", "veryfast", str(out)])
        return out.read_bytes()


def enhance(idea: str, style: str = "") -> dict:
    return {"prompt": f"{idea.strip()}, {style or 'cinematic lighting, highly detailed'}",
            "negative": "blurry, distorted, text, watermark", "caption": idea.strip()[:120]}


def script(topic: str, *, content_language: str, fmt: str, target_seconds: int, audience: str) -> dict:
    beats = BEATS.get(content_language, BEATS["en"])
    n = max(3, min(len(beats), round(target_seconds / 8)))
    chosen = beats[:n - 1] + [beats[-1]]
    per = max(4, min(12, round(target_seconds / n)))
    style = "soft 3D animated film look, warm colours, gentle lighting"
    scenes = []
    for i, line in enumerate(chosen):
        prompt = f"Scene {i + 1} of a story about {topic}, {style}"
        scenes.append({
            "index": i, "duration_seconds": per, "location": "", "image_prompt": prompt,
            "video_prompt": prompt + ", slow camera push-in",
            "narration": line.format(t=topic.strip()), "on_screen_text": "", "mood": "warm",
            "transition": "fade" if i in (0, len(chosen) - 1) else "cut",
        })
    return {
        "title": f"[DEMO] {topic.strip()[:80]}",
        "logline": topic.strip(),
        "description": "Demo rejim: bu namunaviy ssenariy. Haqiqiy ssenariy uchun Sozlamalarda API kalitini kiriting.",
        "tags": ["demo"],
        "style_guide": style,
        "characters": [{"name": "Hero", "description": "a friendly small character with big eyes"}],
        "scenes": scenes,
    }


def metadata(summary: str) -> dict:
    s = summary.strip()
    return {"title": f"[DEMO] {s[:80]}", "description": s, "tags": ["demo"], "instagram_caption": s[:150]}
