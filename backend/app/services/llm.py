"""Matn modellari uchun yagona qatlam: Claude, ChatGPT (OpenAI) yoki Gemini.

Ssenariy, prompt va metama'lumotlar shu yerdan yoziladi. Foydalanuvchi qaysi
modelni tanlasa, butun jarayonni (rejissyor rolini) o'sha model bajaradi.
Har bir funksiya JSON sxemaga mos dict qaytaradi.
"""
from __future__ import annotations

import copy
import json
from typing import Any

import anthropic
import httpx

from ..config import get_settings

TEXT_PROVIDERS = ("claude", "openai", "gemini")
PROVIDER_LABELS = {"claude": "Claude", "openai": "ChatGPT", "gemini": "Gemini"}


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
    if provider == "claude":
        return _claude(system, user, schema, effort=effort, max_tokens=max_tokens)
    if provider == "openai":
        return _openai(system, user, schema, effort=effort, max_tokens=max_tokens)
    return _gemini(system, user, schema, max_tokens=max_tokens)


# --- Claude ---------------------------------------------------------------

def _claude(system: str, user: str, schema: dict, *, effort: str, max_tokens: int) -> dict:
    s = get_settings()
    client = anthropic.Anthropic(api_key=s.anthropic_api_key)
    # Uzun ssenariylar uchun oqim (stream) ishlatiladi: so'rov vaqt chegarasiga tushmaydi.
    # Rad etilsa (refusal), server avtomatik zaxira modelga o'tadi.
    with client.beta.messages.stream(
        model=s.claude_model,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
    ) as stream:
        response = stream.get_final_message()
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude bu so'rovni bajarmadi. Mavzuni o'zgartirib ko'ring.")
    if response.stop_reason == "max_tokens":
        raise RuntimeError("Javob juda uzun bo'lib ketdi. Davomiylikni qisqartiring.")
    text = next(b.text for b in response.content if b.type == "text")
    return json.loads(text)


# --- OpenAI (ChatGPT) -----------------------------------------------------

def _openai(system: str, user: str, schema: dict, *, effort: str, max_tokens: int) -> dict:
    s = get_settings()
    body: dict[str, Any] = {
        "model": s.openai_text_model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "response_format": {"type": "json_schema",
                            "json_schema": {"name": "result", "strict": True, "schema": schema}},
        "max_completion_tokens": max_tokens,
    }
    if s.openai_text_model.startswith(("gpt-5", "o")):
        body["reasoning_effort"] = {"max": "high", "xhigh": "high"}.get(effort, effort)
    resp = httpx.post("https://api.openai.com/v1/chat/completions",
                      headers={"Authorization": f"Bearer {s.openai_api_key}"}, json=body, timeout=600)
    if resp.status_code >= 400:
        raise RuntimeError(f"OpenAI xatosi {resp.status_code}: {resp.text[:400]}")
    choice = resp.json()["choices"][0]
    msg = choice["message"]
    if msg.get("refusal"):
        raise RuntimeError(f"ChatGPT so'rovni bajarmadi: {msg['refusal']}")
    if choice.get("finish_reason") == "length":
        raise RuntimeError("Javob juda uzun bo'lib ketdi. Davomiylikni qisqartiring.")
    return json.loads(msg["content"])


# --- Gemini ---------------------------------------------------------------

def _strip_additional(schema: Any) -> Any:
    if isinstance(schema, dict):
        return {k: _strip_additional(v) for k, v in schema.items() if k != "additionalProperties"}
    if isinstance(schema, list):
        return [_strip_additional(v) for v in schema]
    return schema


def _gemini(system: str, user: str, schema: dict, *, max_tokens: int) -> dict:
    s = get_settings()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{s.gemini_text_model}:generateContent"
    headers = {"x-goog-api-key": s.gemini_api_key, "Content-Type": "application/json"}

    def call(gen_cfg: dict) -> httpx.Response:
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": max_tokens, **gen_cfg},
        }
        return httpx.post(url, headers=headers, json=body, timeout=600)

    resp = call({"responseJsonSchema": schema})
    if resp.status_code == 400:
        # Eski API versiyalari faqat OpenAPI uslubidagi responseSchema'ni qabul qiladi
        resp = call({"responseSchema": _strip_additional(copy.deepcopy(schema))})
    if resp.status_code >= 400:
        raise RuntimeError(f"Gemini xatosi {resp.status_code}: {resp.text[:400]}")
    cands = resp.json().get("candidates") or []
    if not cands:
        raise RuntimeError("Gemini javob qaytarmadi (xavfsizlik filtri bo'lishi mumkin)")
    if cands[0].get("finishReason") == "MAX_TOKENS":
        raise RuntimeError("Javob juda uzun bo'lib ketdi. Davomiylikni qisqartiring.")
    text = "".join(p.get("text", "") for p in cands[0].get("content", {}).get("parts", []))
    return json.loads(text)
