"""FFmpeg bilan ishlash uchun yagona joy.

- `ffmpeg_exe()` ffmpeg'ni topadi: `ACS_FFMPEG` → imageio-ffmpeg ichidagi nusxa → tizimdagi `ffmpeg`.
  Foydalanuvchiga FFmpeg o'rnatish shart emas: imageio-ffmpeg paket bilan birga keladi.
- imageio-ffmpeg'da ffprobe yo'q, shuning uchun davomiylik va oqimlar `ffmpeg -i` chiqishidan
  o'qiladi (`media_info`).
Ilovaning boshqa joylarida "ffmpeg" yoki "ffprobe" nomi to'g'ridan-to'g'ri yozilmaydi.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Sequence


class FFmpegError(RuntimeError):
    """ffmpeg buyrug'i muvaffaqiyatsiz tugadi."""


@lru_cache(maxsize=1)
def ffmpeg_exe() -> str | None:
    explicit = os.environ.get("ACS_FFMPEG", "").strip()
    if explicit and Path(explicit).is_file():
        return explicit
    try:
        import imageio_ffmpeg

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and Path(exe).is_file():
            return exe
    except Exception:  # noqa: BLE001 — imageio-ffmpeg yo'q yoki binari topilmadi
        pass
    return shutil.which("ffmpeg")


def available() -> bool:
    return ffmpeg_exe() is not None


def require() -> str:
    exe = ffmpeg_exe()
    if not exe:
        raise FFmpegError("FFmpeg topilmadi. `pip install imageio-ffmpeg` buyrug'ini bajaring.")
    return exe


def _popen_kwargs() -> dict:
    if os.name == "nt":
        return {"creationflags": 0x08000000}  # CREATE_NO_WINDOW: qora oyna ochilmasin
    return {}


def run(args: Sequence[str | os.PathLike], *, cwd: str | os.PathLike | None = None,
        loglevel: str = "error", timeout: float | None = None) -> subprocess.CompletedProcess:
    """`ffmpeg -hide_banner -loglevel <..> -y <args>` ni bajaradi, xatoda FFmpegError."""
    cmd = [require(), "-hide_banner", "-nostdin", "-loglevel", loglevel, "-y", *map(str, args)]
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, **_popen_kwargs())
    if proc.returncode != 0:
        raise FFmpegError("ffmpeg xatosi:\n" + (proc.stderr or "")[-2500:])
    return proc


_DURATION = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_TIME = re.compile(r"time=\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_VIDEO = re.compile(r"Stream #[^\n]*Video:(?![^\n]*attached pic)[^\n]*?(\d{2,5})x(\d{2,5})")
_AUDIO = re.compile(r"Stream #[^\n]*Audio:")


def _hms(m: re.Match) -> float:
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def media_info(path: str | os.PathLike) -> dict:
    """Fayl haqida: duration (soniya), has_audio, has_video, width, height.

    `Duration: N/A` bo'lsa (ba'zi oqimlar), fayl oxirigacha o'qilib `time=` dan olinadi.
    """
    exe = require()
    proc = subprocess.run([exe, "-hide_banner", "-nostdin", "-i", str(path)], capture_output=True, text=True,
                          encoding="utf-8", errors="replace", **_popen_kwargs())
    err = proc.stderr or ""
    if "Input #0" not in err:
        raise FFmpegError(f"Fayl o'qilmadi: {path}\n{err[-800:]}")
    video = _VIDEO.search(err)
    info = {
        "duration": None,
        "has_audio": bool(_AUDIO.search(err)),
        "has_video": bool(video),
        "width": int(video.group(1)) if video else None,
        "height": int(video.group(2)) if video else None,
    }
    m = _DURATION.search(err)
    if m:
        info["duration"] = _hms(m)
    else:
        full = run(["-i", path, "-f", "null", "-"], loglevel="info").stderr
        times = list(_TIME.finditer(full))
        info["duration"] = _hms(times[-1]) if times else 0.0
    return info


def probe_duration(path: str | os.PathLike) -> float:
    return float(media_info(path)["duration"] or 0.0)


def has_audio(path: str | os.PathLike) -> bool:
    return bool(media_info(path)["has_audio"])


def probe_duration_bytes(data: bytes, ext: str) -> float:
    """Xotiradagi media davomiyligi (vaqtinchalik faylga yozib)."""
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / f"m.{ext}"
        p.write_bytes(data)
        return probe_duration(p)


_FRAME = re.compile(r"frame=\s*(\d+)")


def count_frames(path: str | os.PathLike) -> int:
    """Video kadrlar soni (fayl to'liq dekod qilinadi; testlar va tekshiruv uchun)."""
    err = run(["-i", path, "-map", "0:v:0", "-f", "null", "-"], loglevel="info").stderr
    frames = _FRAME.findall(err)
    return int(frames[-1]) if frames else 0


@lru_cache(maxsize=None)
def has_filter(name: str) -> bool:
    """Ushbu ffmpeg yig'masida filtr bormi (masalan `subtitles` libass talab qiladi)."""
    try:
        out = run(["-filters"], loglevel="error").stdout
    except (FFmpegError, OSError):
        return False
    return re.search(rf"^\s*\S+\s+{re.escape(name)}\s", out, re.M) is not None
