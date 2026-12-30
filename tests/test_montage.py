"""C bo'lim: montaj — vaqt chizig'i, subtitr siljishi, bo'lakli yig'ish, shriftlar."""
from __future__ import annotations

import os
import re
import wave
from pathlib import Path

import pytest

from ai_content_studio.services import ffmpeg_utils, montage
from ai_content_studio.services.montage import FPS, ClipSpec, MontageSpec

needs_ffmpeg = pytest.mark.skipif(not ffmpeg_utils.available(), reason="ffmpeg yo'q")


def _cue_times(srt: str) -> list[tuple[float, float]]:
    def sec(t: str) -> float:
        h, m, rest = t.split(":")
        s, ms = rest.split(",")
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

    return [(sec(a), sec(b)) for a, b in re.findall(r"(\S+) --> (\S+)", srt)]


# --- vaqt chizig'i (ffmpeg'siz) ----------------------------------------------------------------

def test_plan_20x8_with_fades_is_150_5_seconds():
    plan = montage.plan_timeline([8.0] * 20, ["cut"] + ["fade"] * 19)
    assert plan.trans == [0] + [15] * 19
    assert plan.total == 20 * 240 - 19 * 15 == 4515
    assert plan.seconds == pytest.approx(150.5)
    assert plan.starts[1] == 225 and plan.starts[-1] == 19 * 225


def test_subtitles_follow_transitions_regression():
    """v0.2: 20×8 s, 19 fade → film 150.5 s, oxirgi subtitr 160 s da tugardi."""
    caps = [f"{i + 1}-sahna matni, bir oz uzunroq gap." for i in range(20)]
    srt = montage.srt_from_captions([8.0] * 20, caps, ["cut"] + ["fade"] * 19)
    times = _cue_times(srt)
    assert times[-1][1] <= 150.5 + 1e-9
    assert all(b > a for a, b in times)
    assert all(times[k][1] <= times[k + 1][0] for k in range(len(times) - 1))  # ustma-ust tushmaydi
    # 7-klip (indeks 6) subtitri o'sha klip to'liq ko'rinadigan oraliqda
    plan = montage.plan_timeline([8.0] * 20, ["cut"] + ["fade"] * 19)
    cue6 = [t for t in montage.subtitle_cues(plan, caps) if t[2].startswith("7-sahna")]
    assert cue6[0][0] == plan.starts[6] + 15 and cue6[-1][1] == plan.starts[6] + 240 - 15


def test_mixed_transitions_and_short_clips():
    plan = montage.plan_timeline([0.5, 3.0, 0.06, 2.0], ["cut", "fade", "wipeleft", "slideleft"])
    # 0.5 s (15 kadr) → o'tish ko'pi bilan 7; 0.06 s (2 kadr) → 1 kadr < 2, cut bo'ladi
    assert plan.trans == [0, 7, 0, 0]
    assert plan.kinds == ["cut", "fade", "wipeleft", "slideleft"]
    assert all(plan.body(i) >= 0 for i in range(4))
    assert plan.total == sum(plan.frames) - sum(plan.trans)


def test_voice_is_delayed_past_transition_and_clip_is_extended():
    # o'rtadagi klip 3 s, ovoz 2.9 s, ikki tomonda fade → 87 + 15 + 15 kadr kerak
    plan = montage.plan_timeline([4.0, 3.0, 4.0], ["cut", "fade", "fade"], [0, 2.9, 0])
    assert plan.voice[1] == 87
    assert plan.frames[1] == 117 and plan.extended == [1]
    cues = montage.subtitle_cues(plan, ["", "Diktor gapi shu yerda", ""])
    assert cues[0][0] == plan.starts[1] + 15  # o'tish tugagach
    assert cues[-1][1] == plan.starts[1] + 15 + 87  # ovoz tugashi bilan


def test_chunks_cjk_and_latin():
    zh = "你好世界。" + "这是一个很长的中文字幕，用来检查按字符分割是否正常工作。" * 3
    parts = montage._chunks(zh, "short")
    assert len(parts) > 2 and "".join(parts) == zh.replace(" ", "")
    assert all(montage._units(p) <= montage.LINE_UNITS["short"] * 2 for p in parts)
    uz = "Oʻgʻil bola g'oz bilan o'ynadi. " * 6
    parts = montage._chunks(uz, "long")
    assert " ".join(parts) == " ".join(uz.split())
    assert all("ʻ" in p or "'" in p for p in parts)


def test_font_runs_pick_script_fonts():
    s = montage._font_runs("Salom السلام عليكم 你好！ Привет")
    assert f'<font face="{montage.FONT_ARABIC}" size="18">السلام عليكم </font>' in s
    assert f'<font face="{montage.FONT_CJK}">你好！ </font>' in s
    assert s.startswith("Salom ") and s.endswith("Привет")
    plain = montage.srt_text([(0, 30, "السلام")])
    assert "<font" not in plain  # yon .srt fayl teglarsiz


# --- ffmpeg bilan --------------------------------------------------------------------------------

def _clip(tmp: Path, name: str, seconds: float, freq: int, *, audio=True, size="160x90", rate=24) -> Path:
    out = tmp / name
    if not out.exists():
        args = ["-f", "lavfi", "-i", f"testsrc2=size={size}:rate={rate}:duration={seconds}"]
        if audio:
            args += ["-f", "lavfi", "-i", f"sine=frequency={freq}:sample_rate=44100:duration={seconds}", "-shortest"]
        ffmpeg_utils.run([*args, "-c:v", "libx264", "-preset", "ultrafast", str(out)])
    return out


def _audio_seconds(path: Path) -> float:
    err = ffmpeg_utils.run(["-i", path, "-map", "0:a", "-f", "null", "-"], loglevel="info").stderr
    h, m, s = re.findall(r"time=\s*(\d+):(\d+):([\d.]+)", err)[-1]
    return int(h) * 3600 + int(m) * 60 + float(s)


@needs_ffmpeg
def test_render_20x8_fades_exact_length_and_subtitles(tmp_path):
    clips = [ClipSpec(path=_clip(tmp_path, f"c{i}.mp4", 8, 300 + 10 * i), kind="video", duration=8,
                      transition="fade" if i else "cut", caption=f"Sahna {i + 1}. Oʻgʻil bola gʻoz bilan.")
             for i in range(20)]
    out = tmp_path / "film.mp4"
    info = montage.render(MontageSpec(clips=clips, size=(160, 90), burn_subtitles=True), out)
    assert info["duration"] == pytest.approx(150.5, abs=0.1)
    assert info["frames"] == 4515 and ffmpeg_utils.count_frames(out) == 4515
    assert _audio_seconds(out) == pytest.approx(150.5, abs=0.05)
    assert info["subtitles_burned"] is True
    times = _cue_times((tmp_path / "film.srt").read_text(encoding="utf-8"))
    assert len(times) == 20 and times[-1][1] <= info["duration"] + 0.01
    # ish papkasi muvaffaqiyatdan so'ng o'chiriladi
    assert not any((Path(os.environ["ACS_DATA_DIR"]) / "cache" / "montage").glob(montage.spec_key(
        MontageSpec(clips=clips, size=(160, 90), burn_subtitles=True))))


@needs_ffmpeg
def test_render_resumes_from_finished_parts(tmp_path, monkeypatch):
    clips = [ClipSpec(path=_clip(tmp_path, f"r{i}.mp4", 2, 500 + 50 * i), kind="video", duration=2,
                      transition="dissolve" if i else "cut") for i in range(5)]
    spec = MontageSpec(clips=clips, size=(160, 90))
    real = montage._prepare_transition
    calls = {"n": 0}

    def boom(ws, i, *a, **k):
        if i == 3:
            raise RuntimeError("elektr o'chdi")
        calls["n"] += 1
        return real(ws, i, *a, **k)

    monkeypatch.setattr(montage, "_prepare_transition", boom)
    with pytest.raises(RuntimeError):
        montage.render(spec, tmp_path / "x.mp4")
    ws = Path(os.environ["ACS_DATA_DIR"]) / "cache" / "montage" / montage.spec_key(spec)
    assert (ws / "clip0003.done").exists() and not (ws / "trans0003.done").exists()

    monkeypatch.setattr(montage, "_prepare_transition", real)
    info = montage.render(spec, tmp_path / "x.mp4")
    assert info["reused_parts"] == 6  # 4 klip + 2 o'tish qayta kodlanmadi
    assert info["frames"] == 5 * 60 - 4 * 15 == ffmpeg_utils.count_frames(tmp_path / "x.mp4")
    assert not ws.exists()


@needs_ffmpeg
def test_render_images_voice_and_looped_music(tmp_path):
    img = tmp_path / "a.png"
    ffmpeg_utils.run(["-f", "lavfi", "-i", "color=c=teal:size=400x300", "-frames:v", "1", str(img)])
    voice = tmp_path / "v.wav"
    ffmpeg_utils.run(["-f", "lavfi", "-i", "sine=frequency=700:sample_rate=24000:duration=2.4", str(voice)])
    music = tmp_path / "m.mp3"
    ffmpeg_utils.run(["-f", "lavfi", "-i", "sine=frequency=220:duration=1.5", "-c:a", "libmp3lame", str(music)])
    silent = _clip(tmp_path, "s.mp4", 3, 0, audio=False, size="90x160", rate=25)
    clips = [ClipSpec(path=img, kind="image", duration=2, caption="Rasm"),
             ClipSpec(path=img, kind="image", duration=2, transition="fade", caption="Diktor", audio=voice),
             ClipSpec(path=silent, kind="video", transition="wipeleft")]
    out = tmp_path / "mix.mp4"
    info = montage.render(MontageSpec(clips=clips, fmt="short", size=(108, 192), audio_path=music), out)
    # 2-klip ovoz uchun 2.4 s + 0.5 + 0.5 = 3.4 s gacha uzaytiriladi
    assert info["extended_clips"] == [1]
    assert info["frames"] == 60 + 102 + 90 - 15 - 15
    assert ffmpeg_utils.count_frames(out) == info["frames"]
    assert _audio_seconds(out) == pytest.approx(info["frames"] / FPS, abs=0.05)
    assert ffmpeg_utils.media_info(out)["width"] == 108


@needs_ffmpeg
def test_voice_starts_after_transition_in_track(tmp_path, monkeypatch):
    """Diktor ovozi o'tish ichida emas, undan keyin boshlanadi (o'tish so'nishida yutilmaydi)."""
    a = _clip(tmp_path, "q0.mp4", 2, 0, audio=False)
    voice = tmp_path / "beep.wav"
    ffmpeg_utils.run(["-f", "lavfi", "-i", "sine=frequency=1000:sample_rate=48000:duration=1", str(voice)])
    spec = MontageSpec(clips=[ClipSpec(path=a, kind="video", duration=2),
                              ClipSpec(path=a, kind="video", duration=2, transition="fade", audio=voice)],
                       size=(160, 90))
    kept = {}
    real_concat = montage._concat_wav

    def keep(files, out):
        n = real_concat(files, out)
        kept["wav"] = out.read_bytes()
        return n

    monkeypatch.setattr(montage, "_concat_wav", keep)
    montage.render(spec, tmp_path / "beep.mp4")
    p = tmp_path / "track.wav"
    p.write_bytes(kept["wav"])
    with wave.open(str(p)) as w:
        raw = w.readframes(w.getnframes())
    samples = memoryview(raw).cast("h")
    first = next(k for k in range(0, len(samples), 2) if abs(samples[k]) > 1000) // 2
    # 2-klip 45-kadrda boshlanadi (60 - 15), ovoz yana 15 kadr kechikadi → 60-kadr = 2.0 s
    assert first / montage.SAMPLE_RATE == pytest.approx(2.0, abs=0.002)


@needs_ffmpeg
@pytest.mark.skipif(not ffmpeg_utils.has_filter("subtitles"), reason="libass yo'q")
@pytest.mark.parametrize("text", [
    "Oʻzbekcha: oʻgʻil, gʻoz, choʻl. O'g'il g'oz.",
    "Ўзбекча: қўшиқ, ғоз, ҳаво. Русский текст.",
    "العربية: السلام عليكم ورحمة الله",
    "中文字幕：你好，世界！这是测试。",
])
def test_subtitle_scripts_have_no_missing_glyphs(tmp_path, monkeypatch, text):
    """Tizim shriftlarisiz (bo'sh fontconfig — Windows holatiga o'xshash) ham har bir yozuv tizimi
    paketdagi shrift bilan chiziladi: libass "Glyph ... not found" demaydi."""
    conf = tmp_path / "fonts.conf"
    conf.write_text("<?xml version='1.0'?><!DOCTYPE fontconfig SYSTEM 'fonts.dtd'><fontconfig></fontconfig>")
    monkeypatch.setenv("FONTCONFIG_FILE", str(conf))
    montage.fonts_dir()
    ws = Path(os.environ["ACS_DATA_DIR"]) / "cache" / "montage" / "glyphtest"
    ws.mkdir(parents=True, exist_ok=True)
    (ws / "subs.srt").write_text(montage.srt_text([(0, 30, text)], fonts=True), encoding="utf-8")
    err = ffmpeg_utils.run(["-f", "lavfi", "-i", "color=c=black:size=640x360:duration=1:rate=30",
                            "-vf", montage._subs_filter("long"), "-frames:v", "1", "-update", "1", "f.png"],
                           cwd=ws, loglevel="info").stderr
    assert "not found" not in err and "fallback" not in err, err[-1500:]
    assert (ws / "f.png").stat().st_size > 0
