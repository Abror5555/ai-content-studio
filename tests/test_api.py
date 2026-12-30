import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_content_studio.services import ffmpeg_utils
from ai_content_studio.services.montage import ffmpeg_available


@pytest.fixture(scope="module")
def client():
    from ai_content_studio.main import app
    return TestClient(app)


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["ok"] is True


def test_providers_without_keys(client):
    p = client.get("/api/providers").json()["providers"]
    assert p["claude"] is False and p["openai"] is False


def test_languages(client):
    codes = [l["code"] for l in client.get("/api/languages").json()["languages"]]
    assert {"uz", "ru", "en"} <= set(codes)


def test_enhance_demo_without_key(client):
    r = client.post("/api/prompts/enhance", json={"idea": "tog'dagi qal'a"})
    assert r.status_code == 200 and r.json()["demo"] is True


def _make(tmp: Path, name: str, args: list[str]) -> Path:
    out = tmp / name
    ffmpeg_utils.run([*args, str(out)])
    return out


@pytest.mark.skipif(not ffmpeg_available(), reason="ffmpeg yo'q")
def test_upload_and_montage(client, tmp_path):
    v1 = _make(tmp_path, "a.mp4", ["-f", "lavfi", "-i", "testsrc=size=640x360:rate=25:duration=2",
                                   "-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-shortest"])
    v2 = _make(tmp_path, "b.mp4", ["-f", "lavfi", "-i", "testsrc2=size=360x640:rate=30:duration=2"])
    img = _make(tmp_path, "c.png", ["-f", "lavfi", "-i", "color=c=orange:size=800x800", "-frames:v", "1"])

    ids = []
    for f in (v1, v2, img):
        with f.open("rb") as fh:
            r = client.post("/api/assets/upload", files={"file": (f.name, fh)})
        assert r.status_code == 200, r.text
        ids.append(r.json()["id"])

    body = {"format": "short", "burn_subtitles": False, "clips": [
        {"asset_id": ids[0], "caption": "Salom"},
        {"asset_id": ids[1], "transition": "fade", "caption": "Ikkinchi sahna"},
        {"asset_id": ids[2], "duration": 2, "transition": "cut", "caption": "Rasm"},
    ]}
    job = client.post("/api/montage/render", json=body).json()["job"]
    for _ in range(120):
        j = client.get(f"/api/jobs/{job['id']}").json()
        if j["status"] in ("done", "error"):
            break
        time.sleep(0.5)
    assert j["status"] == "done", j
    asset = j["result"]["asset"]
    assert asset["kind"] == "video"
    assert 5.0 < asset["meta"]["duration"] < 6.5  # 2 + 2 + 2 - 0.5 o'tish
    assert asset["meta"]["width"] == 1080 and asset["meta"]["height"] == 1920
    assert client.get(asset["url"]).status_code == 200
