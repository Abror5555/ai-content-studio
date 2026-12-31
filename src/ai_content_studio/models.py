"""MODEL REESTRI — barcha model nomlari faqat shu faylda.

Har model uchun: holati (active / deprecated / shutdown), yopilish sanasi, o'rinbosari, narx (taxmin uchun)
va API xususiyatlari. Ma'lumotlar rasmiy hujjatlardan tekshirilgan (`checked` sanasi bilan); manbalar
`SOURCES` da. Yangi model qo'shish yoki yopilganini belgilash uchun faqat shu faylni o'zgartiring.

Tanlov tartibi (`resolve`): Sozlamalar (settings.json) → .env (masalan OPENAI_TEXT_MODEL) → standart.
.env da yopilgan model yozilgan bo'lsa (v0.2 dan qolgan), u e'tiborsiz qoldiriladi va ogohlantirish beriladi.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import asdict, dataclass, field
from typing import Any

CHECKED = "2026-12-31"

SOURCES = {
    "openai_deprecations": "https://developers.openai.com/api/docs/deprecations",
    "openai_gpt62": "https://developers.openai.com/api/docs/models/gpt-6.2-sol",
    "openai_images": "https://developers.openai.com/api/docs/guides/image-generation",
    "gemini_deprecations": "https://ai.google.dev/gemini-api/docs/deprecations",
    "gemini_pricing": "https://ai.google.dev/gemini-api/docs/pricing",
    "gemini_tts": "https://ai.google.dev/gemini-api/docs/speech-generation",
    "gemini_omni": "https://ai.google.dev/gemini-api/docs/omni",
    "gemini_image": "https://ai.google.dev/gemini-api/docs/image-generation",
    "claude_models": "https://platform.claude.com/docs/en/about-claude/models/overview",
    "claude_fallback": "https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback/server-side-fallback",
    "seedance": "https://docs.byteplus.com/en/docs/ModelArk/seedance-2-6",
    "seedance_api": "https://docs.byteplus.com/en/docs/ModelArk/create-video-generation-task-api",
    "seedance_pricing": "https://docs.byteplus.com/en/docs/ModelArk/1544106",
}

# Narx qoidasi: narx faqat reestrda aniq yozilgan sifat/o'lcham uchun hisoblanadi. Jadvalda yo'q sifat uchun boshqa
# sifat narxi OLINMAYDI — costs.usage_cost "narxi noma'lum" qaytaradi va ilova tasdiq so'raydi.


def resolution_for(spec: "ModelSpec", resolution: str | None) -> str:
    """So'rovga aslida ketadigan sifat: model qo'llamasa 720p (yoki birinchisi). omni/seedance va narx taxmini
    shu funksiyadan foydalanadi — taxmin aynan yuboriladigan sifat bo'yicha."""
    supported = (spec.extra or {}).get("resolutions") or ["720p"]
    if resolution in supported:
        return resolution
    return "720p" if "720p" in supported else supported[0]


def _today() -> dt.date:
    """Bugungi sana (testlarda almashtiriladi)."""
    return dt.date.today()


@dataclass(frozen=True)
class ModelSpec:
    id: str
    role: str
    label: str
    status: str = "active"            # active | deprecated | shutdown
    shutdown: str | None = None        # YYYY-MM-DD (shu kundan boshlab ishlamaydi)
    replacement: str | None = None
    note: str = ""
    price: dict = field(default_factory=dict)
    extra: dict = field(default_factory=dict)

    def is_shut_down(self, today: dt.date | None = None) -> bool:
        if self.status == "shutdown":
            return True
        if self.shutdown:
            return (today or _today()) >= dt.date.fromisoformat(self.shutdown)
        return False

    def public(self, today: dt.date | None = None) -> dict:
        d = asdict(self)
        d["available"] = not self.is_shut_down(today)
        return d


# Rol → .env dagi eski nom (v0.2 bilan moslik)
ENV_NAMES = {
    "text.claude": "CLAUDE_MODEL",
    "text.openai": "OPENAI_TEXT_MODEL",
    "text.gemini": "GEMINI_TEXT_MODEL",
    "image.gemini": "GEMINI_IMAGE_MODEL",
    "image.openai": "OPENAI_IMAGE_MODEL",
    "tts.gemini": "GEMINI_TTS_MODEL",
    "tts.openai": "OPENAI_TTS_MODEL",
    "video.omni": "VEO_MODEL",
    "video.seedance": "SEEDANCE_MODEL",
    "video.seedance_flash": "SEEDANCE_FLASH_MODEL",
}

ROLE_LABELS = {
    "text.claude": "Ssenariy: Claude",
    "text.openai": "Ssenariy: ChatGPT",
    "text.gemini": "Ssenariy: Gemini",
    "image.gemini": "Rasm: Gemini",
    "image.openai": "Rasm: OpenAI",
    "tts.gemini": "Ovoz: Gemini",
    "tts.openai": "Ovoz: OpenAI",
    "video.omni": "Video: Gemini Omni",
    "video.seedance": "Video: Seedance",
    "video.seedance_flash": "Video: Seedance Flash",
}

DEFAULTS = {
    "text.claude": "claude-opus-5-6",
    "text.openai": "gpt-6.2-sol",
    "text.gemini": "gemini-3.8-flash",
    "image.gemini": "gemini-nano-banana-2.1",
    "image.openai": "gpt-image-2.6-flare",
    "tts.gemini": "gemini-3.8-flash-tts",
    "tts.openai": "gpt-4o-mini-tts",
    "video.omni": "gemini-omni-1.2-flash",
    "video.seedance": "dreamina-seedance-2-6-261215",
    "video.seedance_flash": "dreamina-seedance-2-6-flash-261215",
}

GEMINI_VOICES = ["Zephyr", "Puck", "Charon", "Kore", "Fenrir", "Leda", "Orus", "Aoede", "Callirrhoe", "Autonoe",
                 "Enceladus", "Iapetus", "Umbriel", "Algieba", "Despina", "Erinome", "Algenib", "Rasalgethi",
                 "Laomedeia", "Achernar", "Alnilam", "Schedar", "Gacrux", "Pulcherrima", "Achird",
                 "Zubenelgenubi", "Vindemiatrix", "Sadachbia", "Sadaltager", "Sulafat"]
OPENAI_VOICES = ["alloy", "ash", "ballad", "coral", "echo", "fable", "nova", "onyx", "sage", "shimmer", "verse"]

_tok = lambda i, o, **kw: {"kind": "tokens", "input_per_m": i, "output_per_m": o, **kw}  # noqa: E731

_GPT_IMAGE_26_PRICE = {
    "kind": "per_image", "source": "openai_images",
    "per_quality": {
        "1024x1024": {"low": 0.02469, "medium": 0.04347, "high": 0.05268, "xhigh": 0.09366, "max": 0.21072},
        "1536x1024": {"low": 0.01992, "medium": 0.03396, "high": 0.04116, "xhigh": 0.07377, "max": 0.16464},
    },
    "note": "1536x864 va 864x1536 (16:9, 9:16) narxi rasmiy jadvalda yo'q",
}
_SEEDANCE_ASPECTS = ["16:9", "9:16", "1:1", "4:3", "3:4", "21:9"]

REGISTRY: list[ModelSpec] = [
    # --- Claude ------------------------------------------------------------------------------------
    ModelSpec("claude-opus-5-6", "text.claude", "Claude Opus 5.6",
              note="Eng so'nggi Opus. Retirement: 2027-12-21 dan oldin emas.",
              price=_tok(4.0, 20.0, source="claude_models")),
    ModelSpec("claude-sonnet-5-6", "text.claude", "Claude Sonnet 5.6", note="Tezroq va arzonroq.",
              price=_tok(2.0, 10.0, source="claude_models")),
    ModelSpec("claude-opus-5-5", "text.claude", "Claude Opus 5.5", note="Oldingi Opus (server-side fallback bilan).",
              price=_tok(4.0, 20.0, source="claude_models"), extra={"server_fallback": True}),
    ModelSpec("claude-haiku-5-5", "text.claude", "Claude Haiku 5.5", note="Eng tez va arzon.",
              price=_tok(0.10, 0.50, source="claude_models", note="'From' narxi")),
    # --- OpenAI matn ---------------------------------------------------------------------------------
    ModelSpec("gpt-6.2-sol", "text.openai", "GPT-6.2 Sol",
              note="gpt-5 ning rasmiy o'rinbosari. Chat Completions + Structured Outputs.",
              price=_tok(2.0, 10.0, source="openai_gpt62"), extra={"reasoning": True}),
    ModelSpec("gpt-5", "text.openai", "GPT-5", status="shutdown", shutdown="2026-12-11", replacement="gpt-6.2-sol"),
    # --- Gemini matn ---------------------------------------------------------------------------------
    ModelSpec("gemini-3.8-flash", "text.gemini", "Gemini 3.8 Flash",
              price=_tok(1.50, 7.50, source="gemini_pricing",
                     note="2026-12-31 gacha aksiya: $0.75 / $3.75; 2027-01-01 dan $1.50 / $7.50")),
    ModelSpec("gemini-3.5-flash-lite", "text.gemini", "Gemini 3.5 Flash-Lite", note="Arzon variant.",
              price=_tok(0.30, 1.50, source="gemini_pricing", note="taxminiy")),
    ModelSpec("gemini-2.5-flash", "text.gemini", "Gemini 2.5 Flash", status="shutdown", shutdown="2026-12-01",
              replacement="gemini-3.8-flash", note="2026-12-01 dan so'rovlar boshqa modelga yo'naltiriladi."),
    # --- Rasm: Gemini --------------------------------------------------------------------------------
    ModelSpec("gemini-nano-banana-2.1", "image.gemini", "Nano Banana 2.1",
              note="14 tagacha namuna rasm, 4 tagacha qahramon bir xilligi.",
              price={"kind": "per_image", "per_image": {"1K": 0.0336, "2K": 0.0504, "4K": 0.113},
                     "input_per_m": 1.50, "source": "gemini_pricing",
                     "note": "so'rovda imageSize berilmaydi — chiqish 1K"},
              extra={"max_refs": 14, "aspects": ["1:1", "9:16", "16:9", "3:4", "4:3"]}),
    ModelSpec("gemini-2.5-flash-image", "image.gemini", "Nano Banana (2.5 Flash Image)", status="deprecated",
              shutdown="2027-03-15", replacement="gemini-nano-banana-2.1",
              price={"kind": "per_image", "per_image": {"1K": 0.039}, "source": "gemini_pricing", "note": "taxminiy"}),
    # --- Rasm: OpenAI --------------------------------------------------------------------------------
    # Narx o'lcham × sifat bo'yicha ($30/1M chiqish tokeni; rasmiy hisoblagich jadvali). Ilova 16:9 uchun 1536x864,
    # 9:16 uchun 864x1536 so'raydi — bu o'lchamlar jadvalda yo'q, shuning uchun narxi "noma'lum" (tasdiq so'raladi).
    ModelSpec("gpt-image-2.6-flare", "image.openai", "GPT-Image-2.6 Flare", note="Tez, kundalik ish uchun.",
              price=_GPT_IMAGE_26_PRICE,
              extra={"sizes": {"1:1": "1024x1024", "16:9": "1536x864", "9:16": "864x1536"}, "edits": True}),
    ModelSpec("gpt-image-2.6-sunburst", "image.openai", "GPT-Image-2.6 Sunburst", note="Aniqroq, sekinroq.",
              price=_GPT_IMAGE_26_PRICE,
              extra={"sizes": {"1:1": "1024x1024", "16:9": "1536x864", "9:16": "864x1536"}, "edits": True}),
    ModelSpec("gpt-image-2", "image.openai", "GPT-Image-2", status="deprecated", shutdown="2027-02-10",
              replacement="gpt-image-2.6-flare"),
    ModelSpec("gpt-image-1", "image.openai", "GPT-Image-1", status="shutdown", shutdown="2026-10-23",
              replacement="gpt-image-2.6-flare"),
    # --- Ovoz: Gemini --------------------------------------------------------------------------------
    ModelSpec("gemini-3.8-flash-tts", "tts.gemini", "Gemini 3.8 Flash TTS",
              note="Interactions API; uslub speech_metadata da; javob WAV. 130 til (o'zbekcha bor).",
              price={"kind": "audio", "input_per_m": 0.50, "output_per_m": 9.0, "tokens_per_second": 25,
                     "source": "gemini_pricing"},
              extra={"api": "interactions", "voices": GEMINI_VOICES}),
    ModelSpec("gemini-3.8-flash-lite-tts", "tts.gemini", "Gemini 3.8 Flash-Lite TTS", note="Arzonroq (101 til).",
              price={"kind": "audio", "input_per_m": 0.50, "output_per_m": 6.0, "tokens_per_second": 25,
                     "source": "gemini_pricing"},
              extra={"api": "interactions", "voices": GEMINI_VOICES}),
    ModelSpec("gemini-2.5-flash-preview-tts", "tts.gemini", "Gemini 2.5 Flash TTS (preview)", status="shutdown",
              shutdown="2026-11-17", replacement="gemini-3.8-flash-tts"),
    # --- Ovoz: OpenAI --------------------------------------------------------------------------------
    ModelSpec("gpt-4o-mini-tts", "tts.openai", "gpt-4o-mini-tts", status="deprecated", shutdown="2027-01-06",
              note="Rasmiy o'rinbosar (gpt-realtime-2.1-mini) /v1/audio/speech da ishlamaydi. Asosiy ovoz — Gemini.",
              extra={"voices": OPENAI_VOICES}),
    # --- Video: Gemini Omni --------------------------------------------------------------------------
    ModelSpec("gemini-omni-1.2-flash", "video.omni", "Gemini Omni 1.2 Flash",
              note="Interactions API; 3–15 s; 16:9 / 9:16; ovozni o'zi yaratadi; rasmdan video.",
              price={"kind": "per_second",
                     "per_second": {"360p": 0.0232, "720p": 0.0695, "1080p": 0.1043, "4k": 0.2085},
                     "source": "gemini_pricing",
                     "note": "$12/1M video token: 360p 1 931, 720p 5 792, 1080p 8 688, 4k 17 376 token/s; "
                             "1080p va 4k — kattalashtirilgan (upscale)"},
              extra={"api": "interactions", "min": 3, "max": 15, "aspects": ["16:9", "9:16"],
                     "resolutions": ["360p", "720p", "1080p", "4k"], "max_refs": 6}),
    ModelSpec("gemini-omni-1.1-flash", "video.omni", "Gemini Omni 1.1 Flash", status="shutdown",
              shutdown="2026-12-10", replacement="gemini-omni-1.2-flash"),
    ModelSpec("veo-3.0-fast-generate-001", "video.omni", "Veo 3.0 Fast", status="shutdown", shutdown="2026-06-30",
              replacement="gemini-omni-1.2-flash", note="Gemini API'dagi barcha Veo modellari yopilgan."),
    # --- Video: Seedance (BytePlus) ------------------------------------------------------------------
    ModelSpec("dreamina-seedance-2-6-261215", "video.seedance", "Seedance 2.6",
              price={"kind": "video_tokens", "fps": 24, "per_m": {"720p": 11.70, "1080p": 12.80, "4k": 5.20},
                     "source": "seedance_pricing", "note": "720p ≈ $0.25/s, 1080p ≈ $0.62/s, 4k ≈ $1.01/s"},
              extra={"min": 4, "max": 30, "aspects": _SEEDANCE_ASPECTS, "resolutions": ["720p", "1080p", "4k"]}),
    ModelSpec("dreamina-seedance-2-5-260628", "video.seedance", "Seedance 2.5",
              price={"kind": "video_tokens", "fps": 24, "per_m": {"480p": 10.70, "720p": 10.70, "1080p": 11.70},
                     "source": "seedance_pricing", "note": "480p ≈ $0.10/s, 720p ≈ $0.23/s, 1080p ≈ $0.57/s"},
              extra={"min": 4, "max": 30, "aspects": _SEEDANCE_ASPECTS, "resolutions": ["480p", "720p", "1080p"]}),
    ModelSpec("dreamina-seedance-2-6-flash-261215", "video.seedance_flash", "Seedance 2.6 Flash",
              price={"kind": "video_tokens", "fps": 24, "per_m": {"720p": 4.70, "1080p": 4.20},
                     "source": "seedance_pricing",
                     "note": "720p ≈ $0.10/s, 1080p ≈ $0.20/s; 480p narxi manbalarda bir xil emas — noma'lum"},
              extra={"min": 4, "max": 30, "aspects": _SEEDANCE_ASPECTS, "resolutions": ["480p", "720p", "1080p"]}),
    ModelSpec("dreamina-seedance-2-5-flash-261115", "video.seedance_flash", "Seedance 2.5 Flash",
              price={"kind": "video_tokens", "fps": 24, "per_m": {"480p": 7.00, "720p": 7.00},
                     "source": "seedance_pricing", "note": "480p ≈ $0.07/s, 720p ≈ $0.15/s"},
              extra={"min": 4, "max": 30, "aspects": _SEEDANCE_ASPECTS, "resolutions": ["480p", "720p"]}),
]

_BY_ID = {m.id: m for m in REGISTRY}


class ModelUnavailable(RuntimeError):
    """Model yopilgan yoki provayder uni topmadi. Foydalanuvchiga tushunarli xabar bilan."""

    code = "model_unavailable"

    def __init__(self, role: str, model_id: str, *, shutdown: str | None = None, replacement: str | None = None,
                 detail: str = ""):
        self.role, self.model_id, self.shutdown, self.replacement, self.detail = (
            role, model_id, shutdown, replacement, detail)
        when = f" {shutdown} da yopilgan" if shutdown else " endi ishlamayapti (provayder uni topmadi)"
        hint = f" Sozlamalar → Modellar bo'limida «{replacement}» ni tanlang." if replacement else \
            " Sozlamalar → Modellar bo'limida boshqa modelni tanlang."
        super().__init__(f"«{model_id}» modeli{when}.{hint}")

    def as_dict(self) -> dict:
        return {"code": self.code, "role": self.role, "model": self.model_id, "shutdown": self.shutdown,
                "replacement": self.replacement, "message": str(self)}


def get(model_id: str) -> ModelSpec | None:
    return _BY_ID.get(model_id)


def options(role: str) -> list[ModelSpec]:
    return [m for m in REGISTRY if m.role == role]


def roles() -> list[str]:
    return list(DEFAULTS)


# --- Sozlamalar (settings.json) -------------------------------------------------------------------------

def _settings_path():
    from .config import get_settings
    return get_settings().storage_dir / "settings.json"


def load_overrides() -> dict[str, str]:
    p = _settings_path()
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in (data.get("models") or {}).items() if k in DEFAULTS and isinstance(v, str) and v}


_MODEL_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{1,127}$")


def save_overrides(values: dict[str, str | None]) -> dict[str, str]:
    """Rol → model. Bo'sh qiymat — standartga qaytarish. Noma'lum model ID ham qabul qilinadi (yangi model
    chiqsa reestrni kutmasdan sinash uchun), lekin yopilgan modelni tanlab bo'lmaydi."""
    p = _settings_path()
    data: dict[str, Any] = {}
    if p.exists():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
    models = dict(data.get("models") or {})
    for role, value in values.items():
        if role not in DEFAULTS:
            raise ValueError(f"Noma'lum rol: {role}")
        value = (value or "").strip()
        if not value:
            models.pop(role, None)
            continue
        if not _MODEL_ID.match(value):
            raise ValueError(f"Model nomi noto'g'ri: {value}")
        spec = get(value)
        if spec and spec.role != role:
            raise ValueError(f"«{value}» bu rol uchun emas ({spec.role})")
        if spec and spec.is_shut_down():
            raise ModelUnavailable(role, value, shutdown=spec.shutdown, replacement=spec.replacement)
        models[role] = value
    data["models"] = models
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(p)
    return models


def _env_value(role: str) -> str:
    """.env fayli yoki muhit o'zgaruvchisidagi qiymat (config.Settings orqali o'qiladi)."""
    from .config import get_settings
    return str(getattr(get_settings(), ENV_NAMES[role].lower(), "") or "").strip()


def resolve(role: str) -> str:
    """Rol uchun hozir ishlatiladigan model ID."""
    if role not in DEFAULTS:
        raise KeyError(role)
    chosen = load_overrides().get(role)
    if chosen:
        return chosen
    env = _env_value(role)
    if env:
        spec = get(env)
        if not (spec and spec.is_shut_down()):  # .env da qolgan yopilgan model e'tiborsiz qoldiriladi
            return env
    return DEFAULTS[role]


def require(role: str, today: dt.date | None = None) -> ModelSpec:
    """Chaqiruvdan oldin: model yopilgan bo'lsa so'rov yuborilmaydi (ModelUnavailable)."""
    model_id = resolve(role)
    spec = get(model_id) or ModelSpec(model_id, role, model_id, note="Reestrda yo'q (qo'lda kiritilgan)")
    if spec.is_shut_down(today):
        raise ModelUnavailable(role, model_id, shutdown=spec.shutdown, replacement=spec.replacement)
    return spec


_GONE = re.compile(r"model[_ ]not[_ ]found|not[_ ]found|does not exist|no longer (available|supported)|"
                   r"deprecated|has been (shut ?down|retired|removed)|is not supported for|unknown model|"
                   r"invalid model|model .* (is )?not available|decommissioned", re.I)


def check_response(role: str, model_id: str, status: int, body: str) -> None:
    """Provayder javobi "model yo'q / yopilgan" desa — ModelUnavailable."""
    if status in (400, 403, 404, 410) and _GONE.search(body or "") and (model_id in body or status in (404, 410)
                                                                        or "model" in body.lower()):
        spec = get(model_id)
        raise ModelUnavailable(role, model_id, shutdown=spec.shutdown if spec else None,
                               replacement=(spec.replacement if spec else None) or
                               (DEFAULTS[role] if DEFAULTS.get(role) != model_id else None),
                               detail=body[:300])


def status_report(today: dt.date | None = None) -> list[dict]:
    """Sozlamalar sahifasi uchun: har rol, joriy model, standart, variantlar va ogohlantirishlar."""
    overrides = load_overrides()
    out = []
    for role in DEFAULTS:
        current = resolve(role)
        spec = get(current)
        warnings = []
        env = _env_value(role)
        if env and env != current and not overrides.get(role):
            warnings.append(f".env dagi {ENV_NAMES[role]}={env} yopilgan, e'tiborsiz qoldirildi.")
        if spec and spec.status == "deprecated" and spec.shutdown and not spec.is_shut_down(today):
            warnings.append(f"«{current}» {spec.shutdown} da yopiladi.")
        if spec and spec.is_shut_down(today):
            warnings.append(f"«{current}» {spec.shutdown} da yopilgan.")
        out.append({"role": role, "label": ROLE_LABELS[role], "current": current, "default": DEFAULTS[role],
                    "source": "settings" if overrides.get(role) else ("env" if env == current else "default"),
                    "known": spec is not None, "available": not (spec and spec.is_shut_down(today)),
                    "warnings": warnings, "options": [m.public(today) for m in options(role)]})
    return out
