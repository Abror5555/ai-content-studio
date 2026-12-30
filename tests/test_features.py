"""6-bosqich: qahramon namunalari, rasmdan video, narx taxmini va tasdiq, sarf xulosasi."""
from __future__ import annotations

import base64
import datetime as dt
import json
import time

import httpx
import pytest

from ai_content_studio import db, jobs, models, projects, storage
from ai_content_studio.services import demo, script, seedance


def _wait_job(job_id, timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        j = jobs.get(job_id)
        if j["status"] in ("done", "error"):
            return j
        time.sleep(0.1)
    raise AssertionError(f"vazifa tugamadi: {jobs.get(job_id)}")


@pytest.fixture()
def project(client):
    r = client.post("/api/studio/script", json={"topic": "Kirpi va ayiq", "provider": "gemini", "format": "short",
                                                "target_seconds": 24, "audience": "kids"})
    job = _wait_job(r.json()["job"]["id"])
    assert job["status"] == "done", job
    pid = job["result"]["project"]["id"]
    yield projects.get(pid)
    projects.delete(pid)


PNG = demo.image("ref", "1:1")


class FakeHTTP:
    def __init__(self, responder):
        self.calls, self.responder = [], responder

    def __call__(self, url, **kw):
        self.calls.append({"url": url, **kw})
        status, payload = self.responder(url, kw)
        content = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        return httpx.Response(status, content=content, request=httpx.Request("POST", url))


def gemini_image_ok(url, kw):
    return 200, {"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "image/png",
                                                                       "data": base64.b64encode(PNG).decode()}}]}}],
                 "usageMetadata": {"promptTokenCount": 120}}


# --- qahramonlar -------------------------------------------------------------------------------------

def test_script_schema_and_project_keep_scene_characters(project):
    scene_props = script.SCRIPT_SCHEMA["properties"]["scenes"]["items"]["properties"]
    assert scene_props["characters"] == {"type": "array", "items": {"type": "string"}}
    assert project["characters"] == [{"name": "Hero", "description": "a friendly small character with big eyes",
                                      "ref_asset_id": None}]
    assert all(sc["characters"] == ["Hero"] for sc in project["scenes"])


def test_character_ref_demo_then_replace_with_upload(client, project):
    pid = project["id"]
    est = client.post(f"/api/studio/projects/{pid}/characters/0/ref", json={"dry_run": True}).json()["estimate"]
    assert est["total_usd"] == 0 and est["needs_approval"] is False and est["demo_items"] == 1
    r = client.post(f"/api/studio/projects/{pid}/characters/0/ref", json={})
    job = _wait_job(r.json()["job"]["id"])
    assert job["status"] == "done", job
    ref = projects.get(pid)["characters"][0]["ref_asset_id"]
    assert ref and storage.get(ref)["kind"] == "image"
    assert ref in client.get(f"/api/studio/projects/{pid}").json()["assets"]

    up = client.post("/api/assets/upload", files={"file": ("me.png", PNG)}).json()["id"]
    chars = [{"name": "Hero", "description": "o'zim chizgan", "ref_asset_id": up}]
    assert client.put(f"/api/studio/projects/{pid}", json={"characters": chars}).status_code == 200
    assert projects.get(pid)["characters"][0]["ref_asset_id"] == up
    bad = client.put(f"/api/studio/projects/{pid}", json={"characters": [{"name": "A"}, {"name": "a"}]})
    assert bad.status_code == 400
    audio = storage.save_bytes(demo.audio("x"), "mp3", source="test")["id"]
    assert client.put(f"/api/studio/projects/{pid}",
                      json={"characters": [{"name": "Hero", "ref_asset_id": audio}]}).status_code == 400


def test_scene_image_request_carries_character_reference(client, project, settings_env, monkeypatch):
    pid, sid = project["id"], project["scenes"][1]["id"]
    up = client.post("/api/assets/upload", files={"file": ("hero.png", PNG)}).json()["id"]
    client.put(f"/api/studio/projects/{pid}", json={"characters": [
        {"name": "Hero", "description": "kirpi", "ref_asset_id": up}]})
    settings_env(GEMINI_API_KEY="g-test")
    fake = FakeHTTP(gemini_image_ok)
    monkeypatch.setattr(httpx, "post", fake)
    r = client.post(f"/api/studio/projects/{pid}/scenes/{sid}/image", json={"image_provider": "gemini"})
    assert r.status_code == 409 and r.json()["detail"]["code"] == "cost_approval_required"
    est = r.json()["detail"]["estimate"]
    r = client.post(f"/api/studio/projects/{pid}/scenes/{sid}/image",
                    json={"image_provider": "gemini", "approved_usd": est["total_usd"]})
    job = _wait_job(r.json()["job"]["id"])
    assert job["status"] == "done", job
    parts = fake.calls[0]["json"]["contents"][0]["parts"]
    assert parts[0]["inlineData"]["data"] == base64.b64encode(PNG).decode()  # namuna birinchi
    assert "reference images" in parts[-1]["text"]
    assert job["result"]["cost"]["spent_usd"] == pytest.approx(0.0336 + 120 * 1.5 / 1e6, abs=1e-6)


def test_scene_characters_fall_back_to_names_in_text():
    from ai_content_studio.routers import studio

    proj = {"characters": [{"name": "Kirpi"}, {"name": "Ayiq"}, {"name": "Tulki"}]}
    assert [c["name"] for c in studio._scene_characters(proj, {"characters": ["ayiq"]})] == ["Ayiq"]
    sc = {"characters": [], "narration": "Kirpi daraxt ostida", "image_prompt": "a hedgehog (Kirpi) and AYIQ"}
    assert [c["name"] for c in studio._scene_characters(proj, sc)] == ["Kirpi", "Ayiq"]


# --- rasmdan video -----------------------------------------------------------------------------------

def test_scene_video_uses_scene_image_as_first_frame_seedance(client, project, settings_env, monkeypatch):
    pid, sc = project["id"], project["scenes"][0]
    settings_env(BYTEPLUS_API_KEY="b-test")
    sent = []
    monkeypatch.setattr(seedance, "submit", lambda body: sent.append(body) or "task-1")
    monkeypatch.setattr(seedance, "wait", lambda tid, **kw: {"status": "succeeded",
                                                             "content": {"video_url": "https://cdn.example/v.mp4"}})
    video = demo.video("x", "9:16", 4)
    monkeypatch.setattr(httpx, "get", lambda url, **kw: httpx.Response(200, content=video,
                                                                      request=httpx.Request("GET", url)))
    r = client.post(f"/api/studio/projects/{pid}/scenes/{sc['id']}/video",
                    json={"video_provider": "seedance_flash", "approved_usd": 5})
    job = _wait_job(r.json()["job"]["id"])
    assert job["status"] == "done", job
    body = sent[0]
    frame = [c for c in body["content"] if c.get("role") == "first_frame"]
    assert frame and frame[0]["image_url"]["url"].startswith("data:image/")
    assert body["ratio"] == "adaptive"
    image_id = projects.get(pid)["scenes"][0]["image_asset_id"]  # kadr avval yaratildi (demo)
    raw = base64.b64decode(frame[0]["image_url"]["url"].split(",", 1)[1])
    assert raw == storage.path_of(image_id).read_bytes()
    keys = [s["key"] for s in jobs.steps(job["id"])]
    assert keys == [f"scene:{sc['id']}:image", f"scene:{sc['id']}:video"]


def test_scene_video_first_frame_omni_and_switch_off(client, project, settings_env, monkeypatch):
    pid, sc = project["id"], project["scenes"][0]
    img = storage.save_bytes(PNG, "png", source="test")["id"]
    projects.update_scene(pid, sc["id"], image_asset_id=img)
    settings_env(GEMINI_API_KEY="g-test")
    video_b64 = base64.b64encode(demo.video("x", "9:16", 4)).decode()
    fake = FakeHTTP(lambda u, kw: (200, {"steps": [{"type": "model_output", "content": [
        {"type": "video", "data": video_b64, "mime_type": "video/mp4"}]}]}))
    monkeypatch.setattr(httpx, "post", fake)
    for i2v in (True, False):
        r = client.post(f"/api/studio/projects/{pid}/scenes/{sc['id']}/video",
                        json={"video_provider": "omni", "image_to_video": i2v, "approved_usd": 5})
        assert _wait_job(r.json()["job"]["id"])["status"] == "done"
    with_frame, without = fake.calls[0]["json"]["input"], fake.calls[1]["json"]["input"]
    assert with_frame[0] == {"type": "image", "data": base64.b64encode(PNG).decode(), "mime_type": "image/png"}
    assert with_frame[-1]["text"].startswith("Start the video exactly from the first provided image")
    assert isinstance(without, str) or all(p["type"] != "image" or p["data"] != with_frame[0]["data"]
                                           for p in without)


# --- narx taxmini va tasdiq --------------------------------------------------------------------------

PRODUCE = {"mode": "auto", "voice_provider": "gemini", "video_provider": "seedance_flash", "image_provider": "gemini",
           "burn_subtitles": False}


def test_demo_produce_costs_nothing_and_needs_no_approval(client, project):
    est = client.post(f"/api/studio/projects/{project['id']}/produce", json={**PRODUCE, "dry_run": True}).json()
    est = est["estimate"]
    assert est["total_usd"] == 0 and est["paid_items"] == 0 and est["needs_approval"] is False
    assert est["demo_items"] > 0
    r = client.post(f"/api/studio/projects/{project['id']}/produce", json=PRODUCE)
    assert r.status_code == 200
    job = _wait_job(r.json()["job"]["id"])
    assert job["status"] == "done", job
    assert job["result"]["cost"]["spent_usd"] == 0


def test_paid_produce_without_approval_is_409(client, project, settings_env):
    settings_env(BYTEPLUS_API_KEY="b-test", GEMINI_API_KEY="g-test")
    pid = project["id"]
    before = sum(1 for j in jobs.list_jobs(500) if j["kind"] == "produce")
    r = client.post(f"/api/studio/projects/{pid}/produce", json=PRODUCE)
    assert r.status_code == 409
    d = r.json()["detail"]
    assert d["code"] == "cost_approval_required" and "$" in d["message"]
    est = d["estimate"]
    n = len(project["scenes"])
    kinds = [i["kind"] for i in est["items"]]
    # qahramon namunasi + har sahna: ovoz, rasm (birinchi kadr), video
    assert kinds.count("image") == n + 1 and kinds.count("voice") == n and kinds.count("video") == n
    assert est["total_usd"] == pytest.approx(sum(i["usd"] for i in est["items"]), abs=1e-3)
    low = client.post(f"/api/studio/projects/{pid}/produce", json={**PRODUCE, "approved_usd": est["total_usd"] / 2})
    assert low.status_code == 409
    assert sum(1 for j in jobs.list_jobs(500) if j["kind"] == "produce") == before  # vazifa yaratilmadi


def test_estimate_skips_finished_parts(client, project, settings_env):
    settings_env(BYTEPLUS_API_KEY="b-test", GEMINI_API_KEY="g-test")
    pid, first = project["id"], project["scenes"][0]
    vid = storage.save_bytes(demo.video("x", "9:16", 4), "mp4", source="test")["id"]
    aud = storage.save_bytes(demo.audio("salom"), "mp3", source="test")["id"]
    ref = storage.save_bytes(PNG, "png", source="test")["id"]
    projects.update_scene(pid, first["id"], video_asset_id=vid, audio_asset_id=aud)
    projects.update_character(pid, 0, ref_asset_id=ref)
    est = client.post(f"/api/studio/projects/{pid}/produce", json={**PRODUCE, "dry_run": True}).json()["estimate"]
    keys = {i["key"] for i in est["items"]}
    assert not any(k.startswith(f"scene:{first['id']}:") for k in keys)
    assert not any(k.startswith("character:") for k in keys)
    again = client.post(f"/api/studio/projects/{pid}/produce",
                        json={**PRODUCE, "dry_run": True, "regenerate": True}).json()["estimate"]
    assert {f"scene:{first['id']}:video", f"scene:{first['id']}:voice"} <= {i["key"] for i in again["items"]}


def test_paid_produce_reports_spent_cost(client, project, settings_env, monkeypatch):
    settings_env(BYTEPLUS_API_KEY="b-test")
    monkeypatch.setattr(seedance, "submit", lambda body: "task-x")
    monkeypatch.setattr(seedance, "wait", lambda tid, **kw: {
        "status": "succeeded", "content": {"video_url": "https://cdn.example/v.mp4"},
        "usage": {"completion_tokens": 100_000}})
    video = demo.video("x", "9:16", 4)
    monkeypatch.setattr(httpx, "get", lambda url, **kw: httpx.Response(200, content=video,
                                                                      request=httpx.Request("GET", url)))
    pid = project["id"]
    est = client.post(f"/api/studio/projects/{pid}/produce", json={**PRODUCE, "dry_run": True}).json()["estimate"]
    assert est["by_kind"] == {"video": est["total_usd"]}  # ovoz va rasm demo (kalit yo'q)
    r = client.post(f"/api/studio/projects/{pid}/produce", json={**PRODUCE, "approved_usd": est["total_usd"]})
    assert r.status_code == 200
    job = _wait_job(r.json()["job"]["id"])
    assert job["status"] == "done", job
    cost = job["result"]["cost"]
    n = len(project["scenes"])
    assert cost["estimated_usd"] == est["total_usd"] and cost["approved_usd"] == est["total_usd"]
    assert cost["paid_calls"] == n and cost["spent_usd"] == pytest.approx(n * 100_000 * 4.70 / 1e6, abs=1e-6)
    ledger = db.connect().execute("SELECT SUM(usd) FROM cost_ledger WHERE job_id=?", (job["id"],)).fetchone()[0]
    assert cost["spent_usd"] == pytest.approx(ledger, abs=1e-6)


def test_threshold_unknown_price_and_retired_model(client, project, settings_env, monkeypatch):
    pid = project["id"]
    settings_env(BYTEPLUS_API_KEY="b-test", COST_CONFIRM_ABOVE_USD="1000")
    est = client.post(f"/api/studio/projects/{pid}/produce", json={**PRODUCE, "dry_run": True}).json()["estimate"]
    assert est["total_usd"] > 0 and est["needs_approval"] is False
    settings_env(OPENAI_API_KEY="sk-test", COST_CONFIRM_ABOVE_USD="1000")
    monkeypatch.setattr(models, "_today", lambda: dt.date(2027, 1, 5))
    body = {**PRODUCE, "voice_provider": "openai", "video_provider": "none", "dry_run": True}
    est = client.post(f"/api/studio/projects/{pid}/produce", json=body).json()["estimate"]
    assert est["unknown_price_items"] == len(project["scenes"]) and est["needs_approval"] is True
    monkeypatch.setattr(models, "_today", lambda: dt.date(2027, 1, 7))  # gpt-4o-mini-tts yopildi
    r = client.post(f"/api/studio/projects/{pid}/produce", json=body)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "model_unavailable"


def test_create_endpoints_are_gated(client, settings_env):
    settings_env(GEMINI_API_KEY="g-test", BYTEPLUS_API_KEY="b-test")
    cases = [("/api/images/generate", {"prompt": "tog'", "provider": "gemini", "n": 2}),
             ("/api/videos/generate", {"prompt": "dengiz", "provider": "seedance_flash", "duration_seconds": 5}),
             ("/api/prompts/enhance", {"idea": "qal'a", "provider": "gemini"}),
             ("/api/plans", {"topic": "kirpi", "provider": "gemini"}),
             ("/api/metadata", {"summary": "film haqida", "provider": "gemini"}),
             ("/api/plans/generate", {"scenes": [{"video_prompt": "a"}, {"video_prompt": "b"}],
                                      "video_provider": "seedance_flash"})]
    for url, body in cases:
        r = client.post(url, json=body)
        assert r.status_code == 409, (url, r.text)
        est = r.json()["detail"]["estimate"]
        assert est["total_usd"] > 0, url
        dry = client.post(url, json={**body, "dry_run": True})
        assert dry.status_code == 200 and dry.json()["estimate"]["total_usd"] == est["total_usd"]
    img = client.post("/api/images/generate", json={"prompt": "tog'", "dry_run": True, "n": 2}).json()["estimate"]
    assert img["total_usd"] == pytest.approx(2 * 0.0336, abs=1e-4)
