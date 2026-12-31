"""A bandi: model reestri, Sozlamalardan tanlash, yopilgan model xabari, provayder so'rovlari (mock, pulsiz)."""
import base64
import datetime as dt
import json
import re
from pathlib import Path

import httpx
import pytest

from ai_content_studio import models
from ai_content_studio.services import ffmpeg_utils

SRC = Path(__file__).resolve().parents[1] / "src" / "ai_content_studio"
MODEL_ID = re.compile(r"""["'](gpt-\d|gpt-image|gpt-4o|gpt-realtime|gemini-\d|gemini-nano|gemini-omni|claude-(opus|sonnet|haiku|fable)|"""
                      r"""dreamina-seedance|veo-\d|tts-1)""")


# --- Reestr --------------------------------------------------------------------------------------------

def test_model_ids_only_in_registry():
    """Model nomlari faqat models.py da (bitta joy)."""
    offenders = [f"{p.relative_to(SRC)}:{i + 1}" for p in SRC.rglob("*.py") if p.name != "models.py"
                 for i, line in enumerate(p.read_text(encoding="utf-8").splitlines()) if MODEL_ID.search(line)]
    assert offenders == []


def test_defaults_are_registered_and_alive():
    checked = dt.date.fromisoformat(models.CHECKED)
    for role, mid in models.DEFAULTS.items():
        spec = models.get(mid)
        assert spec and spec.role == role, mid
        if role != "tts.openai":  # OpenAI TTS: yopilishi ma'lum, ogohlantirish bilan qoldirilgan
            assert spec.status == "active" and not spec.is_shut_down(checked), mid
        assert spec.price or role == "tts.openai", f"{mid}: narx yo'q"


def test_known_shutdowns_from_task():
    expect = {"gpt-5": "2026-12-11", "gpt-image-1": "2026-10-23", "gemini-2.5-flash-preview-tts": "2026-11-17",
              "veo-3.0-fast-generate-001": "2026-06-30", "gpt-4o-mini-tts": "2027-01-06"}
    for mid, date in expect.items():
        assert models.get(mid).shutdown == date
    assert models.get("gpt-5").replacement == "gpt-6.2-sol"
    assert models.get("veo-3.0-fast-generate-001").replacement == "gemini-omni-1.2-flash"


def test_require_refuses_after_shutdown(monkeypatch):
    monkeypatch.setattr(models, "_today", lambda: dt.date(2027, 1, 5))
    assert models.require("tts.openai").id == "gpt-4o-mini-tts"
    monkeypatch.setattr(models, "_today", lambda: dt.date(2027, 1, 6))
    with pytest.raises(models.ModelUnavailable) as e:
        models.require("tts.openai")
    assert "2027-01-06" in str(e.value) and "Sozlamalar" in str(e.value)


# --- Tanlov tartibi ------------------------------------------------------------------------------------

def test_resolve_precedence(settings_env):
    assert models.resolve("text.openai") == "gpt-6.2-sol"
    settings_env(OPENAI_TEXT_MODEL="gpt-5")  # v0.2 .env dan qolgan yopilgan model
    assert models.resolve("text.openai") == "gpt-6.2-sol"
    report = {r["role"]: r for r in models.status_report()}
    assert any("gpt-5" in w for w in report["text.openai"]["warnings"])
    settings_env(OPENAI_TEXT_MODEL="gpt-6-sol")  # ishlaydigan qo'lda tanlov
    assert models.resolve("text.openai") == "gpt-6-sol"
    models.save_overrides({"text.openai": "gpt-6.2-sol"})
    try:
        assert models.resolve("text.openai") == "gpt-6.2-sol"
    finally:
        models.save_overrides({"text.openai": ""})


def test_save_overrides_validation():
    with pytest.raises(models.ModelUnavailable):
        models.save_overrides({"text.openai": "gpt-5"})
    with pytest.raises(ValueError):
        models.save_overrides({"text.openai": "gemini-3.8-flash"})  # boshqa rol
    with pytest.raises(ValueError):
        models.save_overrides({"text.openai": "bad id with spaces"})
    with pytest.raises(ValueError):
        models.save_overrides({"nope": "x"})


def test_settings_api(client):
    r = client.get("/api/settings/models").json()
    roles = {x["role"]: x for x in r["roles"]}
    assert set(roles) == set(models.DEFAULTS) and r["can_edit"] is True
    assert roles["video.omni"]["current"] == models.DEFAULTS["video.omni"]
    gone = {o["id"]: o for o in roles["text.openai"]["options"]}["gpt-5"]
    assert gone["available"] is False and gone["replacement"] == "gpt-6.2-sol"

    r = client.put("/api/settings/models", json={"models": {"text.claude": "claude-sonnet-5-6"}})
    assert r.status_code == 200
    assert {x["role"]: x for x in r.json()["roles"]}["text.claude"]["current"] == "claude-sonnet-5-6"
    r = client.put("/api/settings/models", json={"models": {"text.openai": "gpt-5"}})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "model_unavailable"
    r = client.put("/api/settings/models", json={"models": {"text.claude": ""}}, headers={"x-forwarded-for": "1.2.3.4"})
    assert r.status_code == 403
    client.put("/api/settings/models", json={"models": {"text.claude": ""}})


# --- Provayder so'rovlari (mock) -----------------------------------------------------------------------

class FakeHTTP:
    def __init__(self, responder):
        self.calls, self.responder = [], responder

    def __call__(self, url, **kw):
        self.calls.append({"url": url, **kw})
        status, payload = self.responder(url, kw)
        content = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        return httpx.Response(status, content=content, request=httpx.Request("POST", url))


@pytest.fixture()
def keys(settings_env):
    settings_env(OPENAI_API_KEY="sk-test", GEMINI_API_KEY="g-test", ANTHROPIC_API_KEY="a-test",
                 BYTEPLUS_API_KEY="b-test")


SCHEMA = {"type": "object", "properties": {"x": {"type": "string"}}, "required": ["x"], "additionalProperties": False}


def test_openai_text_request(keys, monkeypatch):
    from ai_content_studio.services import llm, usage

    fake = FakeHTTP(lambda u, kw: (200, {"model": "gpt-6.2-sol", "choices": [{"message": {"content": '{"x":"ok"}'},
                                                                           "finish_reason": "stop"}],
                                         "usage": {"prompt_tokens": 10, "completion_tokens": 5}}))
    monkeypatch.setattr(httpx, "post", fake)
    with usage.collect() as used:
        assert llm.generate_json("openai", "sys", "user", SCHEMA) == {"x": "ok"}
    body = fake.calls[0]["json"]
    assert fake.calls[0]["url"].endswith("/v1/chat/completions")
    assert body["model"] == "gpt-6.2-sol" and body["messages"][0]["role"] == "developer"
    assert body["response_format"]["json_schema"]["strict"] is True and body["reasoning_effort"] == "medium"
    assert used == [{"provider": "openai", "model": "gpt-6.2-sol", "input_tokens": 10, "output_tokens": 5}]


def test_gemini_text_request(keys, monkeypatch):
    from ai_content_studio.services import llm

    fake = FakeHTTP(lambda u, kw: (200, {"candidates": [{"content": {"parts": [{"text": '{"x":"y"}'}]}}]}))
    monkeypatch.setattr(httpx, "post", fake)
    assert llm.generate_json("gemini", "s", "u", SCHEMA) == {"x": "y"}
    assert "/models/gemini-3.8-flash:generateContent" in fake.calls[0]["url"]
    assert fake.calls[0]["json"]["generationConfig"]["responseJsonSchema"] == SCHEMA


def test_claude_request_fallback_only_where_supported():
    from ai_content_studio.services import llm

    kw, fb = llm._claude_request(models.get("claude-opus-5-6"), "s", "u", SCHEMA, effort="medium", max_tokens=100)
    assert fb is False and "fallbacks" not in kw and "betas" not in kw
    assert kw["output_config"]["format"] == {"type": "json_schema", "schema": SCHEMA}
    kw, fb = llm._claude_request(models.get("claude-opus-5-5"), "s", "u", SCHEMA, effort="low", max_tokens=100)
    assert fb is True and kw["fallbacks"] == "default" and kw["betas"] == [llm.FALLBACK_BETA]


def test_claude_call_with_fake_client(keys, monkeypatch):
    import anthropic

    from ai_content_studio.services import llm

    seen = {}

    class Msg:
        stop_reason = "end_turn"
        model = "claude-opus-5-6"
        usage = type("U", (), {"input_tokens": 7, "output_tokens": 3})()
        content = [type("B", (), {"type": "text", "text": '{"x":"c"}'})()]

    class Stream:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get_final_message(self):
            return Msg()

    class Client:
        def __init__(self, api_key):
            seen["key"] = api_key
            self.messages = self
            self.beta = self

        def stream(self, **kw):
            seen.update(kw)
            return Stream()

    monkeypatch.setattr(anthropic, "Anthropic", Client)
    assert llm.generate_json("claude", "s", "u", SCHEMA) == {"x": "c"}
    assert seen["model"] == "claude-opus-5-6" and seen["key"] == "a-test"


def test_gemini_image_request_with_refs(keys, monkeypatch):
    from ai_content_studio.services import gemini

    png = base64.b64encode(b"\x89PNG\r\n\x1a\nimg").decode()
    fake = FakeHTTP(lambda u, kw: (200, {"candidates": [{"content": {"parts": [{"inlineData": {"data": png}}]}}]}))
    monkeypatch.setattr(httpx, "post", fake)
    out = gemini.generate_image("a fox", aspect_ratio="16:9", refs=[b"\x89PNG\r\n\x1a\nref"])
    assert out == [b"\x89PNG\r\n\x1a\nimg"]
    call = fake.calls[0]
    assert "/models/gemini-nano-banana-2.1:generateContent" in call["url"]
    parts = call["json"]["contents"][0]["parts"]
    assert parts[0]["inlineData"]["mimeType"] == "image/png" and parts[-1] == {"text": "a fox"}
    assert call["json"]["generationConfig"]["imageConfig"] == {"aspectRatio": "16:9"}


def test_openai_image_generation_and_edits(keys, monkeypatch):
    from ai_content_studio.services import openai_images

    b64 = base64.b64encode(b"img").decode()
    fake = FakeHTTP(lambda u, kw: (200, {"data": [{"b64_json": b64}]}))
    monkeypatch.setattr(httpx, "post", fake)
    assert openai_images.generate("p", aspect_ratio="16:9") == [b"img"]
    assert fake.calls[0]["url"].endswith("/v1/images/generations")
    assert fake.calls[0]["json"]["model"] == "gpt-image-2.6-flare" and fake.calls[0]["json"]["size"] == "1536x864"
    openai_images.generate("p", aspect_ratio="9:16", refs=[b"r1", b"r2"])
    edit = fake.calls[1]
    assert edit["url"].endswith("/v1/images/edits") and [f[0] for f in edit["files"]] == ["image[]", "image[]"]
    assert edit["data"]["size"] == "864x1536"
    # o'lchamlar OpenAI qoidalariga mos: 16 ga karrali, 655 360 – 8 294 400 piksel, nisbat 1:3–3:1
    for size in models.get("gpt-image-2.6-flare").extra["sizes"].values():
        w, h = map(int, size.split("x"))
        assert w % 16 == 0 and h % 16 == 0 and 655_360 <= w * h <= 8_294_400 and 1 / 3 <= w / h <= 3


@pytest.fixture()
def wav_b64(tmp_path):
    wav = tmp_path / "a.wav"
    ffmpeg_utils.run(["-f", "lavfi", "-i", "sine=duration=1.2:sample_rate=24000", "-ac", "1", str(wav)])
    return base64.b64encode(wav.read_bytes()).decode()


def test_gemini_tts_interactions_request(keys, monkeypatch, wav_b64):
    from ai_content_studio.services import tts

    resp = {"status": "completed", "steps": [{"type": "model_output",
                                               "content": [{"type": "audio", "mime_type": "audio/wav", "data": wav_b64}]}]}
    fake = FakeHTTP(lambda u, kw: (200, resp))
    monkeypatch.setattr(httpx, "post", fake)
    mp3, demo = tts.synthesize("Salom, do'stlar!", provider="gemini", voice="Puck", style="quvnoq")
    assert demo is False and abs(ffmpeg_utils.probe_duration_bytes(mp3, "mp3") - 1.2) < 0.15
    call = fake.calls[0]
    assert call["url"].endswith("/v1beta/interactions")
    body = call["json"]
    assert body["model"] == "gemini-3.8-flash-tts" and body["response_format"] == {"type": "audio"}
    content = body["input"][0]["content"][0]
    assert content["text"] == "Salom, do'stlar!"  # uslub matnga qo'shilmaydi (aks holda o'qilib ketadi)
    assert content["annotations"] == [{"type": "speech_metadata", "style": "quvnoq"}]
    assert body["generation_config"]["speech_config"] == [{"voice": "Puck"}]


def test_openai_tts_after_shutdown_sends_nothing(keys, monkeypatch):
    from ai_content_studio.services import tts

    fake = FakeHTTP(lambda u, kw: (200, b"mp3"))
    monkeypatch.setattr(httpx, "post", fake)
    monkeypatch.setattr(models, "_today", lambda: dt.date(2027, 2, 1))
    with pytest.raises(models.ModelUnavailable):
        tts.synthesize("salom", provider="openai")
    assert fake.calls == []


def test_omni_request_and_response(keys, monkeypatch):
    from ai_content_studio.services import omni

    spec = models.get("gemini-omni-1.2-flash")
    body = omni.build_request(spec, "a fox runs", aspect_ratio="1:1", duration=40, resolution="2k",
                              first_frame=b"\x89PNG\r\n\x1a\nframe")
    rf = body["response_format"]
    assert rf == {"type": "video", "aspect_ratio": "16:9", "resolution": "720p", "duration": "15s"}
    assert body["input"][0]["type"] == "image" and body["input"][-1]["type"] == "text"
    assert omni.build_request(spec, "x", duration=1)["response_format"]["duration"] == "3s"
    assert omni.build_request(spec, "x")["input"] == "x"

    video = base64.b64encode(b"mp4data").decode()
    fake = FakeHTTP(lambda u, kw: (200, {"status": "completed", "steps": [
        {"type": "user_input"}, {"type": "model_output", "content": [{"type": "video", "data": video}]}]}))
    monkeypatch.setattr(httpx, "post", fake)
    assert omni.generate_video("fox", duration_seconds=8) == b"mp4data"
    assert fake.calls[0]["url"].endswith("/v1beta/interactions")
    assert fake.calls[0]["json"]["model"] == "gemini-omni-1.2-flash"


def test_seedance_first_frame_request(keys):
    from ai_content_studio.services import seedance

    body = seedance.build_request("fox", variant="flash", aspect_ratio="16:9", duration=6,
                                  first_frame=b"\x89PNG\r\n\x1a\nframe")
    frame = body["content"][1]
    assert frame["role"] == "first_frame" and frame["image_url"]["url"].startswith("data:image/png;base64,")
    assert body["ratio"] == "adaptive" and body["model"] == "dreamina-seedance-2-6-flash-261215"
    pro = seedance.build_request("fox", variant="pro", resolution="4k")
    assert pro["resolution"] == "4k" and pro["model"] == "dreamina-seedance-2-6-261215"


@pytest.mark.parametrize("status,body,raises", [
    (404, '{"error":{"message":"models/gpt-5 is not found for API version v1"}}', True),
    (400, '{"error":{"code":"model_not_found","message":"The model `gpt-5` does not exist"}}', True),
    (400, '{"error":{"message":"The model gpt-5 has been deprecated"}}', True),
    (400, '{"error":{"message":"Invalid prompt: too long"}}', False),
    (500, '{"error":{"message":"internal"}}', False),
])
def test_check_response(status, body, raises):
    if raises:
        with pytest.raises(models.ModelUnavailable) as e:
            models.check_response("text.openai", "gpt-5", status, body)
        assert e.value.replacement == "gpt-6.2-sol"
    else:
        models.check_response("text.openai", "gpt-5", status, body)


def test_api_reports_unavailable_model_clearly(client, keys, monkeypatch):
    fake = FakeHTTP(lambda u, kw: (404, {"error": {"message": "models/gpt-6.2-sol is not found"}}))
    monkeypatch.setattr(httpx, "post", fake)
    r = client.post("/api/prompts/enhance", json={"idea": "tog'dagi qal'a", "provider": "openai", "approved_usd": 1})
    assert r.status_code == 409
    d = r.json()["detail"]
    assert d["code"] == "model_unavailable" and d["model"] == "gpt-6.2-sol" and "Sozlamalar" in d["message"]


def test_veo_alias_still_accepted(client):
    r = client.post("/api/videos/generate", json={"prompt": "tog'lar ustida quyosh", "provider": "veo",
                                                  "duration_seconds": 4})
    assert r.status_code == 200 and r.json()["job"]["kind"] == "omni"
