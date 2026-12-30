import time

import pytest
from fastapi.testclient import TestClient

from ai_content_studio.services.montage import ffmpeg_available


@pytest.fixture(scope="module")
def client():
    from ai_content_studio.main import app
    return TestClient(app)


def _wait(client, job_id, timeout=180):
    end = time.time() + timeout
    while time.time() < end:
        job = client.get(f"/api/jobs/{job_id}").json()
        if job["status"] in ("done", "error"):
            return job
        time.sleep(0.3)
    raise AssertionError("vazifa tugamadi")


def test_setup_keys_are_never_returned(client):
    st = client.get("/api/setup/status").json()
    assert st["demo"] is True and st["onboarded"] is False
    secret = "sk-test-abcdefghijklmnop-1234"
    r = client.post("/api/setup/keys", json={"keys": {"openai_api_key": secret}, "onboarded": True})
    assert r.status_code == 200
    body = r.text
    assert secret not in body and "1234" in body
    st = client.get("/api/setup/status").json()
    assert st["onboarded"] is True and st["keys"]["openai_api_key"]["configured"] is True
    assert st["demo"] is False
    assert client.get("/api/providers").json()["providers"]["openai"] is True
    r = client.post("/api/setup/keys", json={"clear": ["openai_api_key"]})
    assert r.json()["keys"]["openai_api_key"]["configured"] is False
    assert client.post("/api/setup/keys", json={"keys": {"evil": "x"}}).status_code == 400


def test_video_providers_catalog(client):
    ids = [p["id"] for p in client.get("/api/video-providers").json()["providers"]]
    assert ids == ["veo", "seedance_flash", "seedance"]


def test_seedance_request_body():
    from ai_content_studio.services import seedance
    body = seedance.build_request("a fox", variant="flash", aspect_ratio="9:16", duration=50, resolution="1080p")
    assert body["model"] == "dreamina-seedance-2-5-flash-261115"
    assert body["duration"] == 30 and body["resolution"] == "720p" and body["ratio"] == "9:16"
    assert body["content"][0] == {"type": "text", "text": "a fox"}
    pro = seedance.build_request("a fox", variant="pro", resolution="1080p")
    assert pro["model"] == "dreamina-seedance-2-5-260628" and pro["resolution"] == "1080p"


@pytest.mark.skipif(not ffmpeg_available(), reason="ffmpeg yo'q")
def test_studio_demo_full_production(client):
    r = client.post("/api/studio/script", json={"topic": "Quyoncha va oy", "provider": "gemini",
                                                "format": "short", "target_seconds": 20, "audience": "kids"})
    job = _wait(client, r.json()["job"]["id"])
    assert job["status"] == "done", job
    project = job["result"]["project"]
    assert project["demo"] is True and project["scenes"]
    pid = project["id"]
    assert any(p["id"] == pid for p in client.get("/api/studio/projects").json()["projects"])

    # qo'lda rejim: rasm yo'q bo'lsa rad etiladi
    r = client.post(f"/api/studio/projects/{pid}/produce", json={"mode": "manual"})
    assert r.status_code == 400

    r = client.post(f"/api/studio/projects/{pid}/produce",
                    json={"mode": "auto", "image_provider": "gemini", "voice_provider": "openai",
                          "video_provider": "none", "burn_subtitles": True})
    job = _wait(client, r.json()["job"]["id"], timeout=300)
    assert job["status"] == "done", job
    out = job["result"]["asset"]
    assert out["kind"] == "video" and out["size"] > 1000
    project = client.get(f"/api/studio/projects/{pid}").json()
    assert project["output_asset_id"] == out["id"]
    assert all(s["image_asset_id"] and s["audio_asset_id"] for s in project["scenes"])

    sid = project["scenes"][0]["id"]
    r = client.post(f"/api/studio/projects/{pid}/scenes/{sid}/video", json={"video_provider": "seedance_flash"})
    job = _wait(client, r.json()["job"]["id"])
    assert job["status"] == "done" and job["result"]["demo"] is True
    assert client.delete(f"/api/studio/projects/{pid}").json()["ok"] is True
