"""D bandi: vazifalar SQLite'da; server qayta yoqilsa to'xtagan sahnadan davom etadi, tayyor qism qayta to'lanmaydi."""
import json
import os
import threading
import time
from collections import Counter

import httpx
import pytest

from ai_content_studio import db, jobs, projects, storage
from ai_content_studio.services import demo, seedance


def _wait_job(job_id, statuses=("done", "error"), timeout=120):
    end = time.time() + timeout
    while time.time() < end:
        j = jobs.get(job_id)
        if j["status"] in statuses:
            return j
        time.sleep(0.1)
    raise AssertionError(f"vazifa tugamadi: {jobs.get(job_id)}")


def _simulate_restart():
    """Yangi jarayon: ulanishlar yopiladi, xotiradagi oqimlar ro'yxati tozalanadi, baza qaytadan o'qiladi."""
    jobs.wait_all()
    db.reset_for_tests()


@pytest.fixture()
def demo_project(client):
    r = client.post("/api/studio/script", json={"topic": "Kirpi va ayiq", "provider": "gemini", "format": "short",
                                                "target_seconds": 30, "audience": "kids"})
    job = _wait_job(r.json()["job"]["id"])
    assert job["status"] == "done", job
    pid = job["result"]["project"]["id"]
    yield projects.get(pid)
    projects.delete(pid)


class FakeSeedance:
    """Pullik Seedance o'rniga: har sahna uchun nechta vazifa yaratilgani va kutilgani sanaladi."""

    def __init__(self, crash_on_scene: int | None):
        self.submits, self.waits = Counter(), Counter()
        self.crash_on_scene, self.crashed = crash_on_scene, False
        self.by_task: dict[str, int] = {}
        self.video = demo.video("x", "9:16", 4)

    def scene_of(self, body):
        return int(body["content"][0]["text"].split("Scene ")[1].split(" ")[0])

    def submit(self, body):
        n = self.scene_of(body)
        self.submits[n] += 1
        tid = f"task-{n}-{self.submits[n]}"
        self.by_task[tid] = n
        return tid

    def wait(self, task_id, **kw):
        n = self.by_task.get(task_id) or int(task_id.split("-")[1])
        self.waits[n] += 1
        if n == self.crash_on_scene and not self.crashed:
            self.crashed = True
            raise ConnectionAbortedError("server o'chdi (simulyatsiya)")
        return {"status": "succeeded", "content": {"video_url": f"https://cdn.example/{task_id}.mp4"},
                "usage": {"completion_tokens": 100_000}}


@pytest.fixture()
def fake_seedance(monkeypatch, settings_env):
    settings_env(BYTEPLUS_API_KEY="b-test")

    def install(crash_on_scene):
        fake = FakeSeedance(crash_on_scene)
        monkeypatch.setattr(seedance, "submit", fake.submit)
        monkeypatch.setattr(seedance, "wait", fake.wait)
        monkeypatch.setattr(httpx, "get", lambda url, **kw: httpx.Response(200, content=fake.video,
                                                                          request=httpx.Request("GET", url)))
        return fake
    return install


PRODUCE = {"mode": "auto", "voice_provider": "gemini", "video_provider": "seedance_flash", "burn_subtitles": False,
           "approved_usd": 100}


def test_resume_after_restart_does_not_pay_twice(client, demo_project, fake_seedance):
    pid, n = demo_project["id"], len(demo_project["scenes"])
    assert n >= 3
    fake = fake_seedance(crash_on_scene=3)
    job_id = client.post(f"/api/studio/projects/{pid}/produce", json=PRODUCE).json()["job"]["id"]
    first = _wait_job(job_id)
    assert first["status"] == "error" and "simulyatsiya" in first["error"]
    # 1–2-sahna tayyor, 3-sahnaning Seedance vazifasi yaratilgan (pul to'langan), lekin natija olinmagan
    assert fake.submits == Counter({1: 1, 2: 1, 3: 1})
    steps = {s["key"]: s for s in jobs.steps(job_id)}
    s3 = next(s for k, s in steps.items() if k.endswith(":video") and s["external_id"] == "task-3-1")
    assert s3["status"] == "submitted"

    # Server "o'chib yondi": vazifa ishlayotgan holatda qolgan deb faraz qilamiz
    db.connect().execute("UPDATE jobs SET status='running' WHERE id=?", (job_id,))
    _simulate_restart()
    resumed = jobs.recover(auto_resume=True)
    assert job_id in resumed
    done = _wait_job(job_id)
    assert done["status"] == "done", done
    # Hech bir sahna uchun ikkinchi marta vazifa yaratilmadi; 3-sahna eski vazifa id bilan kutildi
    assert fake.submits == Counter({i: 1 for i in range(1, n + 1)})
    assert fake.waits[3] == 2 and all(fake.waits[i] == 1 for i in range(1, n + 1) if i != 3)
    project = projects.get(pid)
    assert all(s["video_asset_id"] and storage.get(s["video_asset_id"]) for s in project["scenes"])
    assert project["output_asset_id"] and done["attempts"] == 2
    # sarf: har sahna 100 000 token, bir martadan
    assert done["cost_spent_usd"] > 0
    ledger = db.connect().execute("SELECT COUNT(*) FROM cost_ledger WHERE job_id=? AND provider='seedance'",
                                  (job_id,)).fetchone()[0]
    assert ledger == n


def test_manual_resume_endpoint(client, demo_project, fake_seedance):
    pid = demo_project["id"]
    fake = fake_seedance(crash_on_scene=2)
    job_id = client.post(f"/api/studio/projects/{pid}/produce", json=PRODUCE).json()["job"]["id"]
    assert _wait_job(job_id)["status"] == "error"
    r = client.post(f"/api/jobs/{job_id}/resume")
    assert r.status_code == 200
    assert _wait_job(job_id)["status"] == "done"
    assert fake.submits[1] == 1 and fake.submits[2] == 1
    assert client.get(f"/api/jobs/{job_id}/steps").json()["steps"]


def test_job_survives_restart(client):
    r = client.post("/api/studio/script", json={"topic": "Oy va yulduz", "provider": "claude", "format": "short",
                                                "target_seconds": 20})
    job_id = r.json()["job"]["id"]
    done = _wait_job(job_id)
    _simulate_restart()
    again = client.get(f"/api/jobs/{job_id}").json()
    assert again["status"] == "done" and again["result"] == done["result"]
    projects.delete(done["result"]["project"]["id"])


def test_non_resumable_job_is_marked_interrupted():
    started = threading.Event()
    release = threading.Event()

    def slow(ctx):
        started.set()
        release.wait(5)
        return {}

    job = jobs.submit("youtube", slow, title="yuklash")
    started.wait(5)
    release.set()
    jobs.wait_all()
    db.connect().execute("UPDATE jobs SET status='running' WHERE id=?", (job["id"],))
    _simulate_restart()
    assert jobs.recover(auto_resume=True) == []
    j = jobs.get(job["id"])
    assert j["status"] == "interrupted" and j["resumable"] is False


def test_recover_without_auto_resume_waits_for_button(client):
    job_id = client.post("/api/studio/script", json={"topic": "Qor odam", "provider": "openai", "format": "short",
                                                     "target_seconds": 20}).json()["job"]["id"]
    _wait_job(job_id)
    db.connect().execute("UPDATE jobs SET status='running' WHERE id=?", (job_id,))
    _simulate_restart()
    assert jobs.recover(auto_resume=False) == []
    assert jobs.get(job_id)["status"] == "interrupted"
    jobs.resume(job_id)
    assert _wait_job(job_id)["status"] == "done"


def test_step_done_is_not_repeated():
    calls = Counter()
    crashed = []

    @jobs.runner("_test_steps")
    def run(ctx, params):
        for i in range(3):
            ctx.step(f"s{i}", lambda s, i=i: calls.update([i]) or {"i": i})
            if i == 1 and not crashed:
                crashed.append(True)
                raise RuntimeError("uzildi")
        return {"ok": True}

    job = jobs.start("_test_steps", {})
    assert _wait_job(job["id"])["status"] == "error"
    jobs.resume(job["id"])
    assert _wait_job(job["id"])["status"] == "done"
    assert calls == Counter({0: 1, 1: 1, 2: 1})


def test_assets_json_is_migrated(tmp_path, monkeypatch):
    from ai_content_studio.config import get_settings

    data = tmp_path / "old"
    (data / "assets").mkdir(parents=True)
    (data / "assets" / "abc123.png").write_bytes(b"png")
    (data / "assets.json").write_text(json.dumps({"abc123": {
        "id": "abc123", "filename": "abc123.png", "kind": "image", "source": "gemini", "prompt": "tulki",
        "size": 3, "created_at": 1.0, "url": "/media/abc123.png", "meta": {"demo": False}}}), encoding="utf-8")
    old = os.environ["ACS_DATA_DIR"]
    monkeypatch.setenv("ACS_DATA_DIR", str(data))
    get_settings.cache_clear()
    db.reset_for_tests()
    try:
        item = storage.get("abc123")
        assert item["prompt"] == "tulki" and item["meta"] == {"demo": False} and item["url"] == "/media/abc123.png"
        assert not (data / "assets.json").exists() and (data / "assets.json.migrated").exists()
        assert storage.path_of("abc123").read_bytes() == b"png"
    finally:
        monkeypatch.setenv("ACS_DATA_DIR", old)
        get_settings.cache_clear()
        db.reset_for_tests()


def test_concurrent_asset_writes():
    ids: list[str] = []
    lock = threading.Lock()

    def writer(k):
        for i in range(40):
            a = storage.save_bytes(f"{k}-{i}".encode(), "png", source="test")
            with lock:
                ids.append(a["id"])

    threads = [threading.Thread(target=writer, args=(k,)) for k in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(ids) == 160 and all(storage.get(i) for i in ids)
    for i in ids:
        storage.delete(i)
