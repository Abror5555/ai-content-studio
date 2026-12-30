"""Birinchi ishga tushirish (onboarding) va API kalitlarini boshqarish.

Kalitlar faqat serverda (storage/secrets.json) saqlanadi va hech qachon
frontendga qaytarilmaydi — faqat "kiritilgan/kiritilmagan" va oxirgi 4 belgi.
"""
from fastapi import APIRouter, HTTPException, Request

from ..config import SECRET_FIELDS, get_settings, write_secrets
from ..schemas import SetupKeysRequest
from ..security import can_edit_secrets
from ..services.montage import ffmpeg_available

router = APIRouter(prefix="/api/setup", tags=["setup"])


def _hint(value: str) -> str:
    if not value:
        return ""
    return f"…{value[-4:]}" if len(value) >= 12 else "••••"


def status() -> dict:
    s = get_settings()
    providers = s.providers()
    text_ready = any(providers[p] for p in ("claude", "openai", "gemini"))
    return {
        "onboarded": s.onboarded,
        "keys": {f: {"configured": bool(getattr(s, f)), "hint": _hint(getattr(s, f))} for f in SECRET_FIELDS},
        "providers": providers,
        "demo": not text_ready,
        "ffmpeg": ffmpeg_available(),
        "can_edit": True,
    }


@router.get("/status")
def get_status(request: Request):
    data = status()
    data["can_edit"] = _can_edit(request)
    return data


def _can_edit(request: Request) -> bool:
    # Token bo'lsa middleware uni tekshirgan; tokensiz — faqat to'liq lokal so'rov (proksi/tunnel emas).
    return can_edit_secrets(request.scope)


@router.post("/keys")
def save_keys(req: SetupKeysRequest, request: Request):
    if not _can_edit(request):
        raise HTTPException(403, "Kalitlarni faqat backend ishlayotgan kompyuterdan kiritish mumkin "
                                 "(yoki .env faylida APP_ACCESS_TOKEN o'rnating).")
    unknown = [k for k in [*req.keys, *req.clear] if k not in SECRET_FIELDS]
    if unknown:
        raise HTTPException(400, f"Noma'lum maydon: {', '.join(unknown)}")
    write_secrets(req.keys, clear=req.clear, onboarded=req.onboarded)
    data = status()
    data["can_edit"] = True
    return data
