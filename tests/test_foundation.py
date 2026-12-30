"""1-bosqich: paket tuzilmasi, ma'lumotlar papkasi, ffprobe'siz FFmpeg, CLI, veb fayllarni berish."""
import os
import re
from pathlib import Path

import pytest

from ai_content_studio import cli, paths
from ai_content_studio.services import ffmpeg_utils

SRC = Path(__file__).resolve().parents[1] / "src" / "ai_content_studio"


def test_ffmpeg_comes_from_imageio_ffmpeg():
    """Foydalanuvchida FFmpeg o'rnatilmagan bo'lsa ham ishlashi kerak: binar imageio-ffmpeg ichidan."""
    import imageio_ffmpeg

    exe = ffmpeg_utils.ffmpeg_exe()
    assert exe and Path(exe).is_file()
    assert Path(exe).resolve().is_relative_to(Path(imageio_ffmpeg.__file__).resolve().parent)


def test_ffmpeg_found_without_system_path(monkeypatch):
    import shutil

    monkeypatch.setattr(shutil, "which", lambda *_a, **_k: None)
    ffmpeg_utils.ffmpeg_exe.cache_clear()
    try:
        assert ffmpeg_utils.available()
    finally:
        ffmpeg_utils.ffmpeg_exe.cache_clear()


def test_no_ffprobe_or_raw_ffmpeg_calls_in_source():
    """ffprobe imageio-ffmpeg'da yo'q; ffmpeg faqat ffmpeg_utils orqali chaqiriladi."""
    offenders = []
    for py in SRC.rglob("*.py"):
        text = py.read_text(encoding="utf-8")
        if py.name == "ffmpeg_utils.py":
            continue
        if re.search(r"""["']ffprobe["']|\[\s*["']ffmpeg["']""", text) or "subprocess" in text:
            offenders.append(py.name)
    assert offenders == []


@pytest.fixture()
def media(tmp_path):
    v = tmp_path / "av.mp4"
    ffmpeg_utils.run(["-f", "lavfi", "-i", "testsrc=size=320x240:rate=25:duration=3",
                      "-f", "lavfi", "-i", "sine=frequency=440:duration=3", "-shortest",
                      "-c:v", "libx264", "-c:a", "aac", str(v)])
    silent = tmp_path / "v.mp4"
    ffmpeg_utils.run(["-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=2.5", "-c:v", "libx264", str(silent)])
    audio = tmp_path / "a.mp3"
    ffmpeg_utils.run(["-f", "lavfi", "-i", "sine=duration=1.75", "-c:a", "libmp3lame", str(audio)])
    img = tmp_path / "i.png"
    ffmpeg_utils.run(["-f", "lavfi", "-i", "color=c=red:size=100x50", "-frames:v", "1", str(img)])
    return {"av": v, "silent": silent, "audio": audio, "img": img}


def test_media_info_without_ffprobe(media):
    av = ffmpeg_utils.media_info(media["av"])
    assert abs(av["duration"] - 3.0) < 0.1 and av["has_audio"] and av["has_video"]
    assert (av["width"], av["height"]) == (320, 240)
    sv = ffmpeg_utils.media_info(media["silent"])
    assert abs(sv["duration"] - 2.5) < 0.1 and not sv["has_audio"] and sv["has_video"]
    au = ffmpeg_utils.media_info(media["audio"])
    assert abs(au["duration"] - 1.75) < 0.1 and au["has_audio"] and not au["has_video"]
    im = ffmpeg_utils.media_info(media["img"])
    assert im["has_video"] and (im["width"], im["height"]) == (100, 50)


def test_media_info_bad_file(tmp_path):
    bad = tmp_path / "x.mp4"
    bad.write_bytes(b"not a video")
    with pytest.raises(ffmpeg_utils.FFmpegError):
        ffmpeg_utils.media_info(bad)


def test_data_dir_is_user_folder_not_cwd(monkeypatch, tmp_path):
    monkeypatch.delenv("ACS_DATA_DIR", raising=False)
    monkeypatch.delenv("STORAGE_DIR", raising=False)
    monkeypatch.chdir(tmp_path)
    d = paths.data_dir()
    assert d.name == "ai-content-studio"
    assert not d.resolve().is_relative_to(tmp_path.resolve())


def test_data_dir_override(monkeypatch, tmp_path):
    monkeypatch.setenv("ACS_DATA_DIR", str(tmp_path / "x"))
    assert paths.data_dir() == (tmp_path / "x").resolve()


def test_settings_use_data_dir():
    from ai_content_studio.config import get_settings

    assert get_settings().storage_dir == Path(os.environ["ACS_DATA_DIR"]).resolve()


def test_import_v02(tmp_path):
    old = tmp_path / "backend" / "storage"
    (old / "assets").mkdir(parents=True)
    (old / "projects").mkdir()
    (old / "assets" / "a.png").write_bytes(b"png")
    (old / "projects" / "p.json").write_text("{}")
    (old / "assets.json").write_text("{}")
    (old / "secrets.json").write_text('{"openai_api_key": "x"}')
    (tmp_path / "backend" / ".env").write_text("CLAUDE_MODEL=x\n")
    target = tmp_path / "new"
    r = paths.import_v02(old, target, env=tmp_path / "backend" / ".env")
    assert (target / "assets" / "a.png").read_bytes() == b"png"
    assert (target / "projects" / "p.json").exists() and (target / ".env").exists()
    assert (old / "secrets.json").exists()  # asl fayllar o'chmaydi
    if os.name != "nt":
        assert (target / "secrets.json").stat().st_mode & 0o777 == 0o600
    r2 = paths.import_v02(old, target)
    assert r2["copied"] == [] and len(r2["skipped"]) >= 4  # ustiga yozilmaydi
    assert len(r["copied"]) == 5  # a.png, p.json, assets.json, secrets.json, .env


@pytest.mark.parametrize("host,expected", [("127.0.0.1", True), ("localhost", True), ("::1", True),
                                           ("[::1]", True), ("0.0.0.0", False), ("192.168.1.10", False),
                                           ("example.com", False)])
def test_is_loopback(host, expected):
    assert cli.is_loopback(host) is expected


def test_cli_refuses_network_bind_without_token(monkeypatch, capsys):
    monkeypatch.setenv("APP_ACCESS_TOKEN", "")
    from ai_content_studio.config import get_settings

    get_settings.cache_clear()
    code = cli.main(["--host", "0.0.0.0", "--port", "8799", "--no-browser"])
    assert code == 2
    assert "APP_ACCESS_TOKEN" in capsys.readouterr().err


def test_cli_reports_busy_port(capsys):
    import socket

    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen(1)
        port = s.getsockname()[1]
        assert cli.main(["--port", str(port), "--no-browser"]) == 1
    assert "band" in capsys.readouterr().err


def test_web_files_served(tmp_path, monkeypatch):
    """Paketdagi tayyor veb fayllarni FastAPI o'zi beradi (Node.js kerak emas)."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from ai_content_studio.routers import web

    (tmp_path / "studio").mkdir()
    (tmp_path / "index.html").write_text("<html>bosh</html>", encoding="utf-8")
    (tmp_path / "studio" / "index.html").write_text("<html>studiya</html>", encoding="utf-8")
    monkeypatch.setenv("ACS_WEB_DIR", str(tmp_path))
    app = FastAPI()

    @app.get("/api/health")
    def health():
        return {"ok": True}

    web.mount(app)
    c = TestClient(app, base_url="http://127.0.0.1:8000")
    assert "bosh" in c.get("/").text
    assert "studiya" in c.get("/studio/").text
    assert c.get("/api/health").json() == {"ok": True}


def test_youtube_redirect_follows_port(monkeypatch):
    from ai_content_studio.config import Settings

    monkeypatch.setenv("ACS_PORT", "8123")
    assert Settings().youtube_redirect == "http://localhost:8123/api/youtube/callback"
    assert Settings(youtube_redirect_uri="https://x/cb").youtube_redirect == "https://x/cb"


def test_lan_addresses_are_not_loopback():
    assert all(not cli.is_loopback(ip) for ip in cli.lan_addresses())


def test_browser_url_carries_token_in_fragment():
    from ai_content_studio.cli import browser_url

    assert browser_url("http://127.0.0.1:8000/", "") == "http://127.0.0.1:8000/"
    assert browser_url("http://127.0.0.1:8000/", "a b&c") == "http://127.0.0.1:8000/#token=a%20b%26c"
