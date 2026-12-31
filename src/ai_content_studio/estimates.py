"""Pullik ishdan oldin narx taxmini va tasdiq.

Har pullik endpoint so'rovida `approved_usd` va `dry_run` bor (`schemas.CostApproval`):
  * `dry_run=true` — hech narsa boshlanmaydi, faqat taxmin qaytadi;
  * kalit kiritilgan (pullik) ish bo'lsa va `approved_usd` taxmindan kam (yoki yo'q) bo'lsa — 409
    `{"code": "cost_approval_required", "estimate": {...}}`. Veb shu javobda tasdiq oynasini ochadi va
    so'rovni `approved_usd = estimate.total_usd` bilan qayta yuboradi.
Kalit yo'q (demo) ish $0 va tasdiq so'ramaydi. Narxlar `models.py` reestridan, hisob `costs.usage_cost` bilan:
taxmin ham, ish oxiridagi "sarflandi" ham bir xil formula bilan hisoblanadi.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

from fastapi import HTTPException

from . import costs, models
from .config import get_settings

WORDS_PER_SECOND = 2.3  # ssenariy promptidagi diktor tezligi
CHARS_PER_TOKEN = costs.CHARS_PER_TOKEN

TEXT_ROLE = {"claude": "text.claude", "openai": "text.openai", "gemini": "text.gemini"}
IMAGE_ROLE = {"gemini": "image.gemini", "openai": "image.openai"}
TTS_ROLE = {"gemini": "tts.gemini", "openai": "tts.openai"}
VIDEO_ROLE = {"omni": "video.omni", "seedance": "video.seedance", "seedance_flash": "video.seedance_flash"}
KEY_OF = {"claude": "claude", "openai": "openai", "gemini": "gemini", "omni": "gemini", "seedance": "seedance",
          "seedance_flash": "seedance"}


@dataclass
class Item:
    key: str
    kind: str  # text | image | voice | video
    label: str
    provider: str
    model: str
    usd: float
    known: bool  # reestrda narx bor
    demo: bool  # kalit yo'q — pul sarflanmaydi


def _paid(provider: str) -> bool:
    return get_settings().has_key(KEY_OF.get(provider, provider))


def _item(key: str, kind: str, label: str, provider: str, role: str, usage: dict) -> Item:
    model_id = models.resolve(role)
    if not _paid(provider):
        return Item(key, kind, label, provider, model_id, 0.0, True, True)
    models.require(role)  # yopilgan model — ModelUnavailable (409), pul so'ralmaydi
    usd, known = costs.usage_cost({"model": model_id, **usage})
    return Item(key, kind, label, provider, model_id, round(usd, 6), known, False)


def text(key: str, label: str, provider: str, *, input_chars: int, output_tokens: int) -> Item:
    return _item(key, "text", label, provider, TEXT_ROLE[provider],
                 {"input_tokens": int(input_chars / CHARS_PER_TOKEN), "output_tokens": output_tokens})


def image(key: str, label: str, provider: str, *, aspect_ratio: str = "1:1", prompt: str = "", n: int = 1,
          quality: str = "medium") -> Item:
    from .services import gemini, openai_images
    if provider == "openai":
        size = openai_images.size_for(models.get(models.resolve(IMAGE_ROLE[provider])), aspect_ratio)
    else:
        size = gemini.IMAGE_SIZE
    usage = {"images": n, "size": size, "quality": quality, "input_tokens": int(len(prompt) / CHARS_PER_TOKEN)}
    return _item(key, "image", label, provider, IMAGE_ROLE[provider], usage)


def voice_seconds(text_: str) -> float:
    return max(1.0, len(text_.split()) / WORDS_PER_SECOND)


def voice(key: str, label: str, provider: str, text_: str) -> Item:
    return _item(key, "voice", label, provider, TTS_ROLE[provider],
                 {"chars": len(text_), "audio_seconds": round(voice_seconds(text_), 2)})


def video(key: str, label: str, provider: str, *, seconds: float, resolution: str) -> Item:
    from .services import video_providers

    provider = video_providers.normalize(provider)
    dur = video_providers.clamp_duration(provider, seconds)
    role = VIDEO_ROLE[provider]
    spec = models.get(models.resolve(role))
    sent = models.resolution_for(spec, resolution) if spec else resolution
    if sent != resolution:  # model bu sifatni qo'llamaydi — narx aslida yuboriladigan sifat bo'yicha
        label = f"{label} ({resolution} → {sent})"
    return _item(key, "video", label, provider, role, {"seconds": dur, "resolution": sent})


def summarize(items: list[Item]) -> dict:
    paid = [i for i in items if not i.demo]
    total = round(sum(i.usd for i in paid), 4)
    sums: dict[str, float] = {}
    for i in paid:
        sums[i.kind] = sums.get(i.kind, 0.0) + i.usd
    return {
        "total_usd": total,
        "by_kind": {k: round(v, 4) for k, v in sums.items()},
        "items": [asdict(i) for i in items],
        "paid_items": len(paid),
        "demo_items": len(items) - len(paid),
        "unknown_price_items": sum(1 for i in paid if not i.known),
        "needs_approval": needs_approval(total, paid),
        "currency": "USD",
        "note": "Taxmin: reestrdagi narxlar va o'rtacha uzunliklar bo'yicha. Haqiqiy summa provayder kabinetida.",
    }


def needs_approval(total: float, paid: list[Item]) -> bool:
    if not paid:
        return False
    threshold = float(get_settings().cost_confirm_above_usd or 0.0)
    return total > threshold or any(not i.known for i in paid)


def require(estimate: dict, approved_usd: float | None) -> None:
    """Tasdiq yetarli bo'lmasa 409. Narxi noma'lum pullik ish bo'lsa ham tasdiq kerak."""
    if not estimate["needs_approval"]:
        return
    if approved_usd is not None and approved_usd + 0.005 >= estimate["total_usd"]:
        return
    unknown = estimate.get("unknown_price_items") or 0
    extra = f" {unknown} ta qadamning narxi noma'lum." if unknown else ""
    raise HTTPException(409, {
        "code": "cost_approval_required",
        "message": f"Bu ish taxminan ${estimate['total_usd']:.2f} turadi.{extra} Davom etish uchun tasdiqlang.",
        "estimate": estimate,
    })


def gate(items: list[Item], approved_usd: float | None, dry_run: bool) -> dict:
    """Taxminni hisoblaydi; dry_run bo'lmasa tasdiqni tekshiradi. Taxminni qaytaradi."""
    est = summarize(items)
    if not dry_run:
        require(est, approved_usd)
    return est


def job_extra(est: dict, approved_usd: float | None) -> dict:
    """jobs.start(...) uchun: vazifa yozuvida taxmin va tasdiqlangan summa saqlanadi."""
    return {"cost_estimate_usd": est["total_usd"],
            "cost_approved_usd": approved_usd if est["needs_approval"] else None}
