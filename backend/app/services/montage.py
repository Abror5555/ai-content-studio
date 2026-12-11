"""FFmpeg yordamida montaj: klip va rasmlarni bitta videoga yig'ish.

- Har bir klip bir xil o'lcham, FPS va audio formatiga keltiriladi.
- Rasmlar berilgan davomiylikdagi sekin "zoom" klipga aylantiriladi.
- Klip orasida o'tishlar: cut, fade, dissolve, slideleft, wipeleft.
- Ixtiyoriy fon musiqasi yoki ovoz (narration) qo'shiladi.
- Sahna matnlaridan .srt subtitr fayli yaratiladi.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

FORMATS = {"short": (1080, 1920), "long": (1920, 1080), "square": (1080, 1080)}
FPS = 30
XFADE = {"fade", "dissolve", "slideleft", "wipeleft"}
TRANSITION_SECONDS = 0.5


@dataclass
class ClipSpec:
    path: Path
    kind: str  # "video" | "image"
    duration: float | None = None  # rasm uchun majburiy, video uchun qisqartirish
    transition: str = "cut"  # shu klipga kirishdagi o'tish
    caption: str = ""
    audio: Path | None = None  # sahna ovozi (diktor): klip ovozini almashtiradi


@dataclass
class MontageSpec:
    clips: list[ClipSpec]
    fmt: str = "long"
    audio_path: Path | None = None
    audio_mode: str = "music"  # "music" (klip ovozi bilan aralash) | "replace"
    audio_volume: float = 0.35
    burn_subtitles: bool = False
    extra: dict = field(default_factory=dict)


def ffmpeg_available() -> bool:
    return bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def _run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg xatosi: {proc.stderr[-1500:]}")


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    return float(json.loads(out)["format"]["duration"])


def has_audio(path: Path) -> bool:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    return bool(json.loads(out).get("streams"))


def _normalize(clip: ClipSpec, out: Path, size: tuple[int, int]) -> float:
    """Klipni yagona o'lcham/FPS/audio formatiga keltiradi.

    Rasm: sekin zoom (Ken Burns). Video: kerak bo'lsa oxirgi kadr bilan uzaytiriladi.
    Sahna ovozi (clip.audio) bo'lsa, u klip ovozi o'rniga qo'yiladi.
    """
    w, h = size
    dur = float(clip.duration) if clip.duration else None
    if clip.kind == "image":
        dur = dur or 4.0
        frames = int(dur * FPS)
        vf = (
            f"scale={w * 2}:{h * 2}:force_original_aspect_ratio=increase,crop={w * 2}:{h * 2},"
            f"zoompan=z='min(zoom+0.0008,1.12)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={FPS},"
            "setsar=1,format=yuv420p"
        )
        cmd = ["ffmpeg", "-y", "-loop", "1", "-i", str(clip.path)]
        video_map = "0:v:0"
        src_audio = None
    else:
        src_len = probe_duration(clip.path)
        pad = max(0.0, (dur or src_len) - src_len)
        vf = (
            f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps={FPS},"
            + (f"tpad=stop_mode=clone:stop_duration={pad:.3f}," if pad > 0.05 else "")
            + "format=yuv420p"
        )
        dur = dur or src_len
        cmd = ["ffmpeg", "-y", "-i", str(clip.path)]
        video_map = "0:v:0"
        src_audio = "0:a:0" if has_audio(clip.path) else None

    if clip.audio:
        cmd += ["-i", str(clip.audio)]
        audio_map, af = "1:a:0", ["-af", "apad"]
    elif src_audio:
        audio_map, af = src_audio, ["-af", "apad"]
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
        audio_map, af = "1:a:0", []
    cmd += ["-vf", vf, *af, "-map", video_map, "-map", audio_map, "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-c:a", "aac", "-ar", "48000", "-ac", "2", str(out)]
    _run(cmd)
    return probe_duration(out)


def build_filter(durations: list[float], transitions: list[str]) -> tuple[str, float]:
    """xfade/acrossfade va concat zanjirini quradi. transitions[i] i-klipga kirish o'tishi."""
    # Barcha kirishlarni bitta vaqt bazasiga keltiramiz: concat va xfade aralashganda
    # ffmpeg "timebase do not match" xatosini bermasligi uchun.
    parts: list[str] = [f"[{i}:v]settb=AVTB[s{i}]" for i in range(len(durations))]
    cur_v, cur_a, cur_len = "[s0]", "[0:a]", durations[0]
    for i in range(1, len(durations)):
        t = transitions[i] if transitions[i] in XFADE else "cut"
        nv, na = f"[v{i}]", f"[a{i}]"
        if t == "cut":
            parts.append(f"{cur_v}{cur_a}[s{i}][{i}:a]concat=n=2:v=1:a=1[c{i}]{na}")
            parts.append(f"[c{i}]settb=AVTB{nv}")
            cur_len += durations[i]
        else:
            d = min(TRANSITION_SECONDS, durations[i] / 2, cur_len / 2)
            off = max(0.0, cur_len - d)
            xf = "fade" if t == "dissolve" else t
            parts.append(f"{cur_v}[s{i}]xfade=transition={xf}:duration={d:.3f}:offset={off:.3f}{nv}")
            parts.append(f"{cur_a}[{i}:a]acrossfade=d={d:.3f}{na}")
            cur_len += durations[i] - d
        cur_v, cur_a = nv, na
    parts.append(f"{cur_v}null[vout]")
    parts.append(f"{cur_a}anull[aout]")
    return ";".join(parts), cur_len


def _chunks(text: str, max_words: int = 9) -> list[str]:
    """Uzun matnni subtitr uchun qisqa bo'laklarga ajratadi."""
    words = text.split()
    out, cur = [], []
    for wd in words:
        cur.append(wd)
        if len(cur) >= max_words or (len(cur) >= 4 and wd[-1:] in ".!?;:…"):
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    return out


def srt_from_captions(durations: list[float], captions: list[str]) -> str:
    def ts(sec: float) -> str:
        ms = int(round(sec * 1000))
        h, ms = divmod(ms, 3_600_000)
        m, ms = divmod(ms, 60_000)
        s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"

    lines, t, n = [], 0.0, 1
    for dur, cap in zip(durations, captions):
        parts = _chunks(cap.strip()) if cap.strip() else []
        total_words = sum(len(x.split()) for x in parts) or 1
        cur = t
        for part in parts:
            span = dur * len(part.split()) / total_words
            lines.append(f"{n}\n{ts(cur)} --> {ts(cur + span)}\n{part}\n")
            n += 1
            cur += span
        t += dur
    return "\n".join(lines)


def render(spec: MontageSpec, out_path: Path, on_progress: Callable[[float, str], None] | None = None) -> dict:
    if not ffmpeg_available():
        raise RuntimeError("ffmpeg topilmadi. ffmpeg'ni o'rnating va PATH'ga qo'shing.")
    if not spec.clips:
        raise ValueError("Montaj uchun kamida bitta klip kerak")
    size = FORMATS.get(spec.fmt, FORMATS["long"])
    progress = on_progress or (lambda *_: None)

    with tempfile.TemporaryDirectory(prefix="montage-") as tmp_s:
        tmp = Path(tmp_s)
        normalized, durations = [], []
        for i, clip in enumerate(spec.clips):
            progress(0.1 + 0.6 * i / len(spec.clips), f"Klip {i + 1}/{len(spec.clips)} tayyorlanmoqda")
            p = tmp / f"n{i:03}.mp4"
            durations.append(_normalize(clip, p, size))
            normalized.append(p)

        progress(0.75, "Klip birlashtirilmoqda")
        filt, total = build_filter(durations, [c.transition for c in spec.clips])
        joined = tmp / "joined.mp4"
        cmd = ["ffmpeg", "-y"]
        for p in normalized:
            cmd += ["-i", str(p)]
        cmd += ["-filter_complex", filt, "-map", "[vout]", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "48000", "-movflags", "+faststart", str(joined)]
        _run(cmd)

        srt_text = srt_from_captions(durations, [c.caption for c in spec.clips])
        srt_path = tmp / "subs.srt"
        srt_path.write_text(srt_text, encoding="utf-8")

        current = joined
        if spec.audio_path:
            progress(0.85, "Audio qo'shilmoqda")
            mixed = tmp / "mixed.mp4"
            if spec.audio_mode == "replace":
                af = f"[1:a]volume=1.0,apad,atrim=0:{total:.3f}[aout]"
            else:
                af = (f"[1:a]volume={spec.audio_volume},apad,atrim=0:{total:.3f}[bg];"
                      "[0:a][bg]amix=inputs=2:duration=first:dropout_transition=0[aout]")
            _run(["ffmpeg", "-y", "-i", str(current), "-i", str(spec.audio_path),
                  "-filter_complex", af, "-map", "0:v", "-map", "[aout]",
                  "-c:v", "copy", "-c:a", "aac", "-movflags", "+faststart", str(mixed)])
            current = mixed

        if spec.burn_subtitles and srt_text.strip():
            progress(0.92, "Subtitr yozilmoqda")
            burned = tmp / "burned.mp4"
            fontsize = 14 if spec.fmt == "long" else 11
            style = f"FontSize={fontsize},Outline=2,MarginV=40"
            _run(["ffmpeg", "-y", "-i", str(current), "-vf",
                  f"subtitles={_escape_filter_path(srt_path)}:force_style='{style}'",
                  "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "copy",
                  "-movflags", "+faststart", str(burned)])
            current = burned

        out_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(current, out_path)
        srt_out = out_path.with_suffix(".srt")
        if srt_text.strip():
            srt_out.write_text(srt_text, encoding="utf-8")

    progress(1.0, "Tayyor")
    return {
        "duration": round(probe_duration(out_path), 2),
        "width": size[0], "height": size[1],
        "srt": srt_out.name if srt_text.strip() else None,
    }


def _escape_filter_path(p: Path) -> str:
    # Windows yo'llari (C:\...) uchun ':' va '\' ni ffmpeg filtri uchun qochiramiz
    s = str(p).replace("\\", "/")
    return s.replace(":", r"\:").replace("'", r"\'")
