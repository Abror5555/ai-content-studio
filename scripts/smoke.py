"""O'rnatilgan paketni "toza kompyuter" sharoitida tekshirish (faqat standart kutubxona).

    python scripts/smoke.py [--port 8123] [--keep]

1. `ai-content-studio --no-browser` ni alohida jarayonda, bo'sh ma'lumotlar papkasi, kalitlarsiz va
   PATH'da Node/FFmpeg bo'lmagan holda ishga tushiradi.
2. `/api/health` (ffmpeg: true — imageio-ffmpeg'dan), `/` va `/studio/` (paket ichidagi veb) tekshiriladi.
3. Demo rejimda mavzudan filmgacha: ssenariy → to'liq tayyorlash → montaj → mp4 yuklab olinadi.
Xato bo'lsa chiqish kodi 1 va server jurnali chiqariladi.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path


def http(method: str, url: str, body: dict | None = None, timeout: float = 30) -> tuple[int, bytes]:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"} if data else {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 — faqat lokal manzil
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def wait_job(base: str, job_id: str, timeout: float = 600) -> dict:
    end = time.time() + timeout
    while time.time() < end:
        _, raw = http("GET", f"{base}/api/jobs/{job_id}")
        job = json.loads(raw)
        if job["status"] in ("done", "error", "interrupted"):
            return job
        time.sleep(1)
    raise AssertionError(f"vazifa tugamadi: {job_id}")


def clean_env(data_dir: Path) -> dict:
    env = {k: v for k, v in os.environ.items()
           if not k.endswith("_API_KEY") and k not in ("IMAGEIO_FFMPEG_EXE", "ACS_FFMPEG", "APP_ACCESS_TOKEN")}
    exe_dir = str(Path(shutil.which("ai-content-studio") or sys.executable).parent)
    system = [r"C:\Windows\System32", r"C:\Windows"] if os.name == "nt" else []
    env["PATH"] = os.pathsep.join([exe_dir, *system])  # Node va FFmpeg PATH'da yo'q
    env["ACS_DATA_DIR"] = str(data_dir)
    env["PYTHONUTF8"] = "1"
    return env


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8123)
    ap.add_argument("--keep", action="store_true", help="ma'lumotlar papkasini o'chirmaslik")
    a = ap.parse_args()
    base = f"http://127.0.0.1:{a.port}"
    data = Path(tempfile.mkdtemp(prefix="acs-smoke-"))
    env = clean_env(data)
    for tool in ("node", "ffmpeg", "ffprobe"):
        found = shutil.which(tool, path=env["PATH"])
        assert not found, f"{tool} PATH'da qoldi: {found}"
    cmd = shutil.which("ai-content-studio", path=env["PATH"])
    assert cmd, "ai-content-studio buyrug'i topilmadi (paket o'rnatilmagan)"
    log = open(data / "server.log", "w", encoding="utf-8")
    proc = subprocess.Popen([cmd, "--no-browser", "--port", str(a.port)], env=env, stdout=log,
                            stderr=subprocess.STDOUT)
    ok = False
    try:
        for _ in range(120):
            try:
                status, raw = http("GET", f"{base}/api/health", timeout=2)
                if status == 200:
                    break
            except OSError:
                pass
            time.sleep(0.5)
        health = json.loads(raw)
        assert health.get("ffmpeg") is True, f"ffmpeg topilmadi: {health}"
        for page in ("/", "/studio/", "/settings/"):
            status, raw = http("GET", base + page)
            assert status == 200 and b"<html" in raw[:2000].lower(), f"{page}: {status}"
        print("veb va API: OK")

        status, raw = http("POST", f"{base}/api/studio/script",
                           {"topic": "Kirpi va ayiq", "provider": "claude", "format": "short", "target_seconds": 24})
        assert status == 200, raw
        job = wait_job(base, json.loads(raw)["job"]["id"])
        assert job["status"] == "done", job
        pid = job["result"]["project"]["id"]
        status, raw = http("POST", f"{base}/api/studio/projects/{pid}/produce",
                           {"mode": "auto", "voice_provider": "gemini", "video_provider": "seedance_flash",
                            "burn_subtitles": True})
        assert status == 200, raw
        job = wait_job(base, json.loads(raw)["job"]["id"])
        assert job["status"] == "done", job
        asset = job["result"]["asset"]
        status, raw = http("GET", base + asset["url"], timeout=120)
        assert status == 200 and len(raw) > 10_000, (status, len(raw))
        meta = asset["meta"]
        print(f"demo film: {meta['duration']} s, {meta['width']}x{meta['height']}, {len(raw)} bayt, "
              f"subtitr yozildi: {meta.get('subtitles_burned')}")
        assert meta["duration"] > 5 and meta["width"] == 1080 and meta["height"] == 1920
        ok = True
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()
        if not ok:
            print((data / "server.log").read_text(encoding="utf-8", errors="replace")[-6000:])
        if not a.keep:
            shutil.rmtree(data, ignore_errors=True)
    print("SMOKE OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
