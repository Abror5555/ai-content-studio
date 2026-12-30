"""Matn modellari uchun yagona qatlam: Claude, ChatGPT (OpenAI) yoki Gemini.

Ssenariy, prompt va metama'lumotlar shu yerdan yoziladi. Foydalanuvchi qaysi modelni tanlasa,
butun jarayonni (rejissyor rolini) o'sha model bajaradi. Har funksiya JSON sxemaga mos dict qaytaradi.
Model nomlari `models.py` reestridan olinadi.
"""
from __future__ import annotations

import copy
import json
from typing import Any

import anthropic
import httpx

from .. import models
from ..config import get_settings
from . import usage

TEXT_PROVIDERS = ("claude", "openai", "gemini")
PROVIDER_LABELS = {"claude": "Claude", "openai": "ChatGPT", "gemini": "Gemini"}
FALLBACK_BETA = "server-side-fallback-2026-07-01"


class NotConfigured(RuntimeError):
    """Kerakli API kaliti kiritilmagan (demo rejimga o'tish uchun signal)."""


def is_configured(provider: str) -> bool:
    return get_settings().has_key(provider)


def generate_json(provider: str, system: str, user: str, schema: dict[str, Any], *,
                  effort: str = "medium", max_tokens: int = 16000) -> dict:
    if provider not in TEXT_PROVIDERS:
        raise ValueError(f"Noma'lum model: {provider}")
    if not is_configured(provider):
        raise NotConfigured(f"{PROVIDER_LABELS[provider]} uchun API kaliti kiritilmagan")
    spec = models.require(f"text.{provider}")
    if provider == "claude":
        return _claude(spec, system, user, schema, effort=effort, max_tokens=max_tokens)
    if provider == "openai":
        return _openai(spec, system, user, schema, effort=effort, max_tokens=max_tokens)
    return _gemini(spec, system, user, schema, max_tokens=max_tokens)


# --- Claude ---------------------------------------------------------------

def _claude_request(spec: models.ModelSpec, system: str, user: str, schema: dict, *, effort: str,
                    max_tokens: int) -> tuple[dict, bool]:
    kwargs: dict[str, Any] = {
        "model": spec.id,
        "max_tokens": max_tokens,
        "system": system,
        "messages": [{"role": "user", "content": user}],
        "output_config": {"effort": effort, "format": {"type": "json_schema", "schema": schema}},
    }
    # Server-side fallback faqat hujjatda ko'rsatilgan modellarda (beta), aks holda 400 bo'ladi
    fallback = bool(spec.extra.get("server_fallback"))
    if fallback:
        kwargs["betas"] = [FALLBACK_BETA]
        kwargs["fallbacks"] = "default"
    return kwargs, fallback


def _claude(spec: models.ModelSpec, system: str, user: str, schema: dict, *, effort: str, max_tokens: int) -> dict:
    s = get_settings()
    client = anthropic.Anthropic(api_key=s.anthropic_api_key)
    kwargs, fallback = _claude_request(spec, system, user, schema, effort=effort, max_tokens=max_tokens)
    # Uzun ssenariylar uchun oqim (stream): so'rov vaqt chegarasiga tushmaydi
    try:
        api = client.beta.messages if fallback else client.messages
        with api.stream(**kwargs) as stream:
            response = stream.get_final_message()
    except anthropic.APIStatusError as exc:
        models.check_response("text.claude", spec.id, exc.status_code, str(exc))
        raise RuntimeError(f"Claude xatosi {exc.status_code}: {str(exc)[:400]}") from exc
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude bu so'rovni bajarmadi. Mavzuni o'zgartirib ko'ring.")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("Javob juda uzun bo'lib ketdi. Davomiylikni qisqartiring.")
    u = getattr(response, "usage", None)
    usage.record("claude", getattr(response, "model", spec.id) or spec.id,
                 input_tokens=getattr(u, "input_tokens", 0) or 0, output_tokens=getattr(u, "output_tokens", 0) or 0)
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)


# --- OpenAI (ChatGPT) -----------------------------------------------------

def _openai_body(spec: models.ModelSpec, system: str, user: str, schema: dict, *, effort: str,
                 max_tokens: int) -> dict:
    body: dict[str, Any] = {
        "model": spec.id,
        "messages": [{"role": "developer", "content": system}, {"role": "user", "content": user}],
        "response_format": {"type": "json_schema",
                            "json_schema": {"name": "result", "strict": True, "schema": schema}},
        "max_completion_tokens": max_tokens,
    }
    if spec.extra.get("reasoning"):
        # Chat Completions'da reasoning_effort; "none" va "max" bu yerda ishlatilmaydi
        body["reasoning_effort"] = {"max": "high", "xhigh": "high", "none": "low"}.get(effort, effort)
    return body


def _openai(spec: models.ModelSpec, system: str, user: str, schema: dict, *, effort: str, max_tokens: int) -> dict:
    s = get_settings()
    body = _openai_body(spec, system, user, schema, effort=effort, max_tokens=max_tokens)
    resp = httpx.post("https://api.openai.com/v1/chat/completions",
                      headers={"Authorization": f"Bearer {s.openai_api_key}"}, json=body, timeout=600)
    if resp.status_code >= 400:
        models.check_response("text.openai", spec.id, resp.status_code, resp.text)
        raise RuntimeError(f"OpenAI xatosi {resp.status_code}: {resp.text[:400]}")
    data = resp.json()
    choice = data["choices"][0]
    msg = choice["message"]
    if msg.get("refusal"):
        raise RuntimeError(f"ChatGPT so'rovni bajarmadi: {msg['refusal']}")
    if choice.get("finish_reason") == "length":
        raise RuntimeError("Javob juda uzun bo'lib ketdi. Davomiylikni qisqartiring.")
    u = data.get("usage") or {}
    usage.record("openai", data.get("model") or spec.id, input_tokens=u.get("prompt_tokens", 0),
                 output_tokens=u.get("completion_tokens", 0))
    return json.loads(msg["content"])


# --- Gemini ---------------------------------------------------------------

def _strip_additional(schema: Any) -> Any:
    if isinstance(schema, dict):
        return {k: _strip_additional(v) for k, v in schema.items() if k != "additionalProperties"}
    if isinstance(schema, list):
        return [_strip_additional(v) for v in schema]
    return schema


def _gemini(spec: models.ModelSpec, system: str, user: str, schema: dict, *, max_tokens: int) -> dict:
    s = get_settings()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{spec.id}:generateContent"
    headers = {"x-goog-api-key": s.gemini_api_key, "Content-Type": "application/json"}

    def call(gen_cfg: dict) -> httpx.Response:
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": max_tokens, **gen_cfg},
        }
        return httpx.post(url, headers=headers, json=body, timeout=600)

    resp = call({"responseJsonSchema": schema})
    if resp.status_code == 400 and "responseJsonSchema" in resp.text:
        # Eski API versiyalari faqat OpenAPI uslubidagi responseSchema'ni qabul qiladi
        resp = call({"responseSchema": _strip_additional(copy.deepcopy(schema))})
    if resp.status_code >= 400:
        models.check_response("text.gemini", spec.id, resp.status_code, resp.text)
        raise RuntimeError(f"Gemini xatosi {resp.status_code}: {resp.text[:400]}")
    data = resp.json()
    cands = data.get("candidates") or []
    if not cands:
        raise RuntimeError("Gemini javob qaytarmadi (xavfsizlik filtri bo'lishi mumkin)")
    if cands[0].get("finishReason") == "MAX_TOKENS":
        raise RuntimeError("Javob juda uzun bo'lib ketdi. Davomiylikni qisqartiring.")
    meta = data.get("usageMetadata") or {}
    usage.record("gemini", data.get("modelVersion") or spec.id, input_tokens=meta.get("promptTokenCount", 0),
                 output_tokens=(meta.get("candidatesTokenCount", 0) or 0) + (meta.get("thoughtsTokenCount", 0) or 0))
    text = "".join(p.get("text", "") for p in cands[0].get("content", {}).get("parts", []))
    return json.loads(text)
