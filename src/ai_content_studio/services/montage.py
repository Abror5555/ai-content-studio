"""FFmpeg yordamida montaj: klip va rasmlarni bitta videoga yig'ish (v0.3, bo'lakli).

Nega bo'lakli: v0.2 barcha klipni bitta `filter_complex` ga berardi. O'lchov: 40 klip (5 daqiqa)
8.3 GB xotira oldi, xotira klip soniga chiziqli o'sadi — 20 daqiqalik film (150 klip) 15 GB lik
mashinaga sig'maydi. Endi har bir ffmpeg buyrug'i bitta klip yoki bitta o'tish bilan ishlaydi.

Vaqt chizig'i (kadrlarda, FPS=30):
- N_i — i-klip uzunligi, d_i — i-klipga kirish o'tishi (cut uchun 0).
- S_0 = 0, S_i = S_{i-1} + N_{i-1} - d_i, film uzunligi = S_n + N_n = sum(N) - sum(d).
- Klip uch qismga bo'linadi: bosh (d_i kadr), tana, dum (d_{i+1} kadr).
  Film = tana_0, o'tish_1(dum_0 × bosh_1), tana_1, o'tish_2, ... — barcha bo'laklar bir xil
  parametrlarda kodlanadi va concat demuxer bilan `-c copy` ulanadi.
- Ovoz: har klip uchun aynan N_i*1600 namuna PCM (48 kHz / 30 fps = 1600). O'tishda dum ovozi
  so'nadi, bosh ovozi ochiladi. Diktor ovozi d_i ga kechiktiriladi, shunda o'tishda yutilmaydi;
  sig'masa klip uzaytiriladi (`extended`). Hammasi bitta WAV ga ulanadi, AAC bir marta kodlanadi.
- Subtitr ana shu vaqt chizig'idan yoziladi (v0.2 da o'tishlar hisobga olinmagani uchun suriladi edi).

Bo'laklar ma'lumotlar papkasidagi `cache/montage/<kalit>/` ga yoziladi: montaj uzilsa, qayta
ishga tushganda tayyor bo'laklar qayta kodlanmaydi. Muvaffaqiyatdan keyin papka o'chiriladi.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import shutil
import threading
import time
import wave
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Callable

from .. import paths
from . import ffmpeg_utils
from .ffmpeg_utils import has_audio, probe_duration  # noqa: F401 — boshqa modullar shu yerdan oladi

FORMATS = {"short": (1080, 1920), "long": (1920, 1080), "square": (1080, 1080)}
FPS = 30
SAMPLE_RATE = 48000
SPF = SAMPLE_RATE // FPS  # bir kadrga to'g'ri keladigan audio namunalari: 1600
XFADE = {"fade", "dissolve", "slideleft", "wipeleft"}
TRANSITION_SECONDS = 0.5
TRANSITION_FRAMES = round(TRANSITION_SECONDS * FPS)
LAYOUT_VERSION = 1  # bo'lak formati o'zgarsa oshiriladi (eski kesh ishlatilmaydi)
CACHE_MAX_AGE = 3 * 24 * 3600

FINAL_VIDEO = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]
INTERMEDIATE_VIDEO = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p"]
PCM = ["-c:a", "pcm_s16le", "-ar", str(SAMPLE_RATE), "-ac", "2"]

# Subtitr shriftlari (paket ichida, OFL). Har bir yozuv tizimi uchun aniq shrift: tizim
# shriftlariga (fontconfig) suyanilmaydi — Windows'da ular bo'lmasligi mumkin.
FONT_FILES = ("NotoSans-Medium.ttf", "NotoSansArabic-Medium.ttf", "NotoSansSC-Medium.ttf", "OFL.txt")
FONT_DEFAULT = "Noto Sans Medium"
FONT_ARABIC = "Noto Sans Arabic Medium"
FONT_CJK = "Noto Sans SC Medium"
_ARABIC = ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF))
_CJK = ((0x2E80, 0x2FDF), (0x3000, 0x30FF), (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xF900, 0xFAFF),
        (0xFF00, 0xFFEF), (0x20000, 0x2FA1F))
# Bitta subtitr satrining taxminiy sig'imi (CJK belgisi 2 birlik hisoblanadi)
LINE_UNITS = {"long": 44, "short": 26, "square": 30}


@dataclass
class ClipSpec:
    path: Path
    kind: str  # "video" | "image"
    duration: float | None = None  # rasm uchun majburiy, video uchun qisqartirish/uzaytirish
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
    size: tuple[int, int] | None = None  # o'lchamni majburlash (testlar uchun); odatda fmt dan
    extra: dict = field(default_factory=dict)


@dataclass
class Plan:
    """Kadrlarda hisoblangan vaqt chizig'i."""
    frames: list[int]  # N_i
    trans: list[int]  # d_i (d_0 = 0)
    kinds: list[str]  # i-klipga kirish o'tishi ("cut" yoki xfade nomi)
    starts: list[int]  # S_i
    voice: list[int]  # diktor ovozi uzunligi (kadr), yo'q bo'lsa 0
    extended: list[int] = field(default_factory=list)  # ovoz sig'ishi uchun uzaytirilgan kliplar

    @property
    def total(self) -> int:
        return self.starts[-1] + self.frames[-1] if self.frames else 0

    @property
    def seconds(self) -> float:
        return self.total / FPS

    def din(self, i: int) -> int:
        return self.trans[i]

    def dout(self, i: int) -> int:
        return self.trans[i + 1] if i + 1 < len(self.trans) else 0

    def body(self, i: int) -> int:
        return self.frames[i] - self.din(i) - self.dout(i)


def ffmpeg_available() -> bool:
    return ffmpeg_utils.available()


def _run(args: list[str], cwd: Path | None = None) -> None:
    """ffmpeg argumentlari (dastur nomisiz). Xatoda FFmpegError (RuntimeError)."""
    ffmpeg_utils.run(args, cwd=cwd)


# --- vaqt chizig'i ---------------------------------------------------------------------------

def _transition_frames(kind: str, prev_frames: int, cur_frames: int) -> int:
    if kind not in XFADE:
        return 0
    d = min(TRANSITION_FRAMES, prev_frames // 2, cur_frames // 2)
    return d if d >= 2 else 0


def plan_timeline(durations: list[float], transitions: list[str],
                  voice_seconds: list[float] | None = None) -> Plan:
    """Kliplar uzunligi (soniya) va o'tishlardan kadrlik reja.

    Diktor ovozi berilsa, u kirish o'tishidan keyin boshlanadi va chiqish o'tishigacha tugashi
    kerak: N_i >= d_i + ovoz + d_{i+1}. Sig'masa klip uzaytiriladi.
    """
    n = len(durations)
    if n == 0:
        raise ValueError("Montaj uchun kamida bitta klip kerak")
    frames = [max(1, round(float(d) * FPS)) for d in durations]
    kinds = ["cut"] + [(t if t in XFADE else "cut") for t in transitions[1:n]]
    voice = [math.ceil(float(v) * FPS - 1e-6) if v else 0 for v in (voice_seconds or [0.0] * n)]
    extended: set[int] = set()
    trans = [0] * n
    for _ in range(4):  # uzaytirish d ni oshirishi mumkin — barqaror bo'lguncha
        trans = [0] + [_transition_frames(kinds[i], frames[i - 1], frames[i]) for i in range(1, n)]
        changed = False
        for i in range(n):
            need = voice[i] + trans[i] + (trans[i + 1] if i + 1 < n else 0)
            if voice[i] and frames[i] < need:
                frames[i] = need
                extended.add(i)
                changed = True
        if not changed:
            break
    starts = [0] * n
    for i in range(1, n):
        starts[i] = starts[i - 1] + frames[i - 1] - trans[i]
    return Plan(frames=frames, trans=trans, kinds=kinds, starts=starts, voice=voice, extended=sorted(extended))


# --- subtitr ---------------------------------------------------------------------------------

def _in(cp: int, ranges) -> bool:
    return any(a <= cp <= b for a, b in ranges)


def _is_cjk(ch: str) -> bool:
    return _in(ord(ch), _CJK)


def _tokens(text: str) -> list[str]:
    """So'zlar; CJK belgilari alohida token (ular orasida bo'sh joy yo'q)."""
    out: list[str] = []
    for word in text.split():
        buf = ""
        for ch in word:
            if _is_cjk(ch):
                if buf:
                    out.append(buf)
                    buf = ""
                out.append(ch)
            else:
                buf += ch
        if buf:
            out.append(buf)
    return out


def _units(tok: str) -> int:
    return sum(2 if _is_cjk(c) else 1 for c in tok)


def _join(tokens: list[str]) -> str:
    s = ""
    for t in tokens:
        if s and not (_is_cjk(t[0]) or _is_cjk(s[-1])):
            s += " "
        s += t
    return s


_STOP = set(".!?;:…。！？；：")


def _chunks(text: str, fmt: str = "long") -> list[str]:
    """Matnni subtitr bo'laklariga ajratadi: har biri ko'pi bilan ~2 satr (libass o'zi o'raydi)."""
    limit = LINE_UNITS.get(fmt, LINE_UNITS["long"]) * 2
    out, cur, size = [], [], 0
    for tok in _tokens(text):
        u = _units(tok) + (0 if not cur or _is_cjk(tok[0]) else 1)
        if cur and size + u > limit:
            out.append(_join(cur))
            cur, size = [], 0
            u = _units(tok)
        cur.append(tok)
        size += u
        if tok[-1] in _STOP and size >= limit // 3:
            out.append(_join(cur))
            cur, size = [], 0
    if cur:
        out.append(_join(cur))
    return out


def _ts(frame: int) -> str:
    ms = round(frame * 1000 / FPS)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def subtitle_cues(plan: Plan, captions: list[str], fmt: str = "long") -> list[tuple[int, int, str]]:
    """(boshlanish kadri, tugash kadri, matn). Klip to'liq ko'rinadigan oraliqda, diktor bo'lsa
    uning ovozi davomida; o'tishlarda subtitr ko'rsatilmaydi. Bo'laklar uzunligi belgilarga mutanosib."""
    cues: list[tuple[int, int, str]] = []
    for i, cap in enumerate(captions):
        parts = _chunks(" ".join((cap or "").split()), fmt)
        if not parts:
            continue
        start = plan.starts[i] + plan.din(i)
        end = plan.starts[i] + plan.frames[i] - plan.dout(i)
        if plan.voice[i]:
            end = min(end, start + plan.voice[i])
        if end - start < len(parts):
            continue
        weights = [max(1, sum(_units(t) for t in _tokens(p))) for p in parts]
        total_w, acc = sum(weights), 0
        bounds = [start]
        for w in weights:
            acc += w
            bounds.append(start + round((end - start) * acc / total_w))
        for k, p in enumerate(parts):
            if bounds[k + 1] > bounds[k]:
                cues.append((bounds[k], bounds[k + 1], p))
    return cues


ARABIC_SCALE = 1.3  # Noto Sans Arabic bir xil o'lchamda lotindan ancha mayda ko'rinadi (kadrda tekshirildi)


def _font_size(fmt: str) -> int:
    return 14 if fmt == "long" else 11


def _font_runs(text: str, fmt: str = "long") -> str:
    """Arab va CJK bo'laklarini o'z shrifti bilan o'raydi (SRT `<font face>` tegi, libass tushunadi)."""
    def tag(font: str | None, s: str) -> str:
        if not font:
            return s
        if font == FONT_ARABIC:
            return f'<font face="{font}" size="{round(_font_size(fmt) * ARABIC_SCALE)}">{s}</font>'
        return f'<font face="{font}">{s}</font>'

    def script(ch: str) -> str | None:
        cp = ord(ch)
        if _in(cp, _ARABIC):
            return FONT_ARABIC
        if _in(cp, _CJK):
            return FONT_CJK
        return None

    out, cur_font, buf = [], None, ""
    for ch in text:
        f = script(ch)
        if ch.isspace() or ch in ".,!?;:-()\"'«»0123456789":
            f = cur_font  # neytral belgilar oldingi bo'lakda qoladi
        if f != cur_font and buf:
            out.append(tag(cur_font, buf))
            buf = ""
        cur_font = f
        buf += ch
    if buf:
        out.append(tag(cur_font, buf))
    return "".join(out)


def srt_text(cues: list[tuple[int, int, str]], *, fonts: bool = False, fmt: str = "long") -> str:
    blocks = []
    for n, (a, b, text) in enumerate(cues, 1):
        body = _font_runs(text, fmt) if fonts else text
        blocks.append(f"{n}\n{_ts(a)} --> {_ts(b)}\n{body}\n")
    return "\n".join(blocks)


def srt_from_captions(durations: list[float], captions: list[str], transitions: list[str] | None = None,
                      fmt: str = "long") -> str:
    """Moslik uchun: kliplar uzunligi va o'tishlardan SRT (o'tishlar hisobga olinadi)."""
    plan = plan_timeline(durations, transitions or ["cut"] * len(durations))
    return srt_text(subtitle_cues(plan, captions, fmt))


def subtitle_style(fmt: str) -> str:
    return f"FontName={FONT_DEFAULT},FontSize={_font_size(fmt)},Outline=2,Shadow=0,MarginV=40"


# --- ish papkasi va kesh ---------------------------------------------------------------------

def fonts_dir() -> Path:
    """Paketdagi shriftlar ma'lumotlar papkasiga bir marta ko'chiriladi (ffmpeg nisbiy yo'l bilan oladi)."""
    target = paths.data_dir() / "cache" / "fonts"
    target.mkdir(parents=True, exist_ok=True)
    src = resources.files("ai_content_studio").joinpath("fonts")
    for name in FONT_FILES:
        s = src.joinpath(name)
        if not s.is_file():
            continue
        dst = target / name
        data = s.read_bytes()
        if not dst.exists() or dst.stat().st_size != len(data):
            tmp = dst.with_suffix(dst.suffix + ".part")
            tmp.write_bytes(data)
            os.replace(tmp, dst)
    return target


def _file_sig(p: Path | None) -> list | None:
    if not p:
        return None
    st = Path(p).stat()
    return [str(Path(p).resolve()), st.st_size, st.st_mtime_ns]


def spec_key(spec: MontageSpec) -> str:
    data = {
        "v": LAYOUT_VERSION, "fmt": spec.fmt, "size": list(spec.size or ()), "burn": spec.burn_subtitles,
        "clips": [{"src": _file_sig(c.path), "kind": c.kind, "dur": c.duration, "tr": c.transition,
                   "cap": c.caption, "audio": _file_sig(c.audio)} for c in spec.clips],
    }
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:20]


def _prune(root: Path, keep: str) -> None:
    if not root.exists():
        return
    now = time.time()
    for d in root.iterdir():
        if d.is_dir() and d.name != keep:
            try:
                if now - d.stat().st_mtime > CACHE_MAX_AGE:
                    shutil.rmtree(d, ignore_errors=True)
            except OSError:
                pass


_LOCKS: dict[str, threading.Lock] = {}
_LOCKS_GUARD = threading.Lock()


def _lock_for(key: str) -> threading.Lock:
    """Bir xil montaj ikki marta bosilsa, ikkinchisi birinchisini kutadi (bir papkaga ikki yozuvchi)."""
    with _LOCKS_GUARD:
        return _LOCKS.setdefault(key, threading.Lock())


class _Workspace:
    """Bo'laklar papkasi. Buyruq natijalari `.part` nomida yoziladi va muvaffaqiyatdan so'ng
    ko'chiriladi; `<nom>.done` belgisi bo'lsa buyruq qayta bajarilmaydi."""

    def __init__(self, key: str):
        root = paths.data_dir() / "cache" / "montage"
        root.mkdir(parents=True, exist_ok=True)
        _prune(root, key)
        self.dir = root / key
        self.dir.mkdir(exist_ok=True)
        os.utime(self.dir)
        self.reused = 0

    def done(self, name: str) -> bool:
        return (self.dir / f"{name}.done").exists()

    def run(self, name: str, args: list[str], outputs: list[str]) -> None:
        """args ichida chiqish fayllari `{out:<fayl>}` ko'rinishida yoziladi."""
        if self.done(name):
            self.reused += 1
            return
        real = []
        for a in args:
            if a.startswith("{out:") and a.endswith("}"):
                fname = a[5:-1]
                stem, _, ext = fname.rpartition(".")
                real.append(f"{stem}.part.{ext}")
            else:
                real.append(a)
        _run(real, cwd=self.dir)
        for fname in outputs:
            stem, _, ext = fname.rpartition(".")
            os.replace(self.dir / f"{stem}.part.{ext}", self.dir / fname)
        (self.dir / f"{name}.done").write_text("ok", encoding="utf-8")


# --- bo'laklarni tayyorlash ------------------------------------------------------------------

def _video_chain(clip: ClipSpec, frames: int, size: tuple[int, int]) -> str:
    w, h = size
    if clip.kind == "image":
        return (f"scale={w * 2}:{h * 2}:force_original_aspect_ratio=increase,crop={w * 2}:{h * 2},"
                f"zoompan=z='min(zoom+0.0008,1.12)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
                f":s={w}x{h}:fps={FPS},setsar=1,format=yuv420p,trim=end_frame={frames},settb=1/{FPS},"
                "setpts=PTS-STARTPTS")
    return (f"setpts=PTS-STARTPTS,scale={w}:{h}:force_original_aspect_ratio=decrease,"
            f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps={FPS},"
            f"tpad=stop_mode=clone:stop_duration={frames / FPS + 1:.3f},trim=end_frame={frames},"
            f"settb=1/{FPS},setpts=PTS-STARTPTS,format=yuv420p")


AFMT = f"aresample={SAMPLE_RATE},aformat=sample_fmts=s16:sample_rates={SAMPLE_RATE}:channel_layouts=stereo"


def _subs_filter(fmt: str) -> str:
    return (f"subtitles=filename=subs.srt:fontsdir=../../fonts:charenc=UTF-8:"
            f"force_style='{subtitle_style(fmt)}'")


def _prepare_clip(ws: _Workspace, i: int, clip: ClipSpec, plan: Plan, size: tuple[int, int],
                  fmt: str, burn: bool) -> None:
    n, din, dout, body = plan.frames[i], plan.din(i), plan.dout(i), plan.body(i)
    inputs: list[str] = ["-i", str(clip.path)]
    src_audio = clip.kind != "image" and not clip.audio and has_audio(clip.path)
    if clip.audio:
        inputs += ["-i", str(clip.audio)]
        achain = (f"[1:a]{AFMT},adelay=delays={din * SPF}S:all=1,apad,atrim=end_sample={n * SPF},"
                  "asetpts=PTS-STARTPTS")
    elif src_audio:
        achain = f"[0:a]{AFMT},apad,atrim=end_sample={n * SPF},asetpts=PTS-STARTPTS"
    else:
        inputs += ["-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate={SAMPLE_RATE}"]
        achain = f"[1:a]{AFMT},atrim=end_sample={n * SPF},asetpts=PTS-STARTPTS"

    parts = [("head", 0, din), ("body", din, din + body), ("tail", n - dout, n)]
    parts = [p for p in parts if p[2] > p[1]]
    names = "".join(f"[v{k}]" for k, _, _ in parts)
    anames = "".join(f"[a{k}]" for k, _, _ in parts)
    graph = [f"[0:v]{_video_chain(clip, n, size)},split={len(parts)}{names}" if len(parts) > 1
             else f"[0:v]{_video_chain(clip, n, size)}[v{parts[0][0]}]",
             f"{achain},asplit={len(parts)}{anames}" if len(parts) > 1 else f"{achain}[a{parts[0][0]}]"]
    args = list(inputs)
    outputs: list[str] = []
    for k, a, b in parts:
        vchain = f"[v{k}]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS"
        if k == "body" and burn:
            vchain += f",setpts=PTS+{plan.starts[i] + din},{_subs_filter(fmt)},setpts=PTS-STARTPTS"
        graph.append(f"{vchain}[ov{k}]")
        graph.append(f"[a{k}]atrim=start_sample={a * SPF}:end_sample={b * SPF},asetpts=PTS-STARTPTS[oa{k}]")
    args += ["-filter_complex", ";".join(graph)]
    for k, a, b in parts:
        vcodec = FINAL_VIDEO if k == "body" else INTERMEDIATE_VIDEO
        vname, aname = f"clip{i:04}_{k}.mp4", f"clip{i:04}_{k}.wav"
        args += ["-map", f"[ov{k}]", "-frames:v", str(b - a), *vcodec, "-an", "{out:" + vname + "}"]
        args += ["-map", f"[oa{k}]", *PCM, "{out:" + aname + "}"]
        outputs += [vname, aname]
    ws.run(f"clip{i:04}", args, outputs)


def _prepare_transition(ws: _Workspace, i: int, plan: Plan, fmt: str, burn: bool) -> None:
    d = plan.din(i)
    kind = plan.kinds[i]
    xf = "fade" if kind == "dissolve" else kind
    sec = f"{d / FPS:.6f}"
    vchain = (f"[0:v]settb=AVTB[p];[1:v]settb=AVTB[c];[p][c]xfade=transition={xf}:duration={sec}:offset=0,"
              f"fps={FPS},settb=1/{FPS},setpts=PTS-STARTPTS")
    if burn:
        vchain += f",setpts=PTS+{plan.starts[i]},{_subs_filter(fmt)},setpts=PTS-STARTPTS"
    graph = [f"{vchain}[v]",
             f"[2:a]afade=t=out:ss=0:ns={d * SPF}[x];[3:a]afade=t=in:ss=0:ns={d * SPF}[y];"
             f"[x][y]amix=inputs=2:normalize=0:duration=longest,{AFMT},atrim=end_sample={d * SPF}[a]"]
    prev, cur = f"clip{i - 1:04}_tail", f"clip{i:04}_head"
    name = f"trans{i:04}"
    args = ["-i", f"{prev}.mp4", "-i", f"{cur}.mp4", "-i", f"{prev}.wav", "-i", f"{cur}.wav",
            "-filter_complex", ";".join(graph),
            "-map", "[v]", "-frames:v", str(d), *FINAL_VIDEO, "-an", "{out:" + name + ".mp4}",
            "-map", "[a]", *PCM, "{out:" + name + ".wav}"]
    ws.run(name, args, [f"{name}.mp4", f"{name}.wav"])


def _sequence(plan: Plan) -> list[str]:
    """Film bo'laklari tartibi (kengaytmasiz nomlar)."""
    seq = []
    for i in range(len(plan.frames)):
        if i > 0 and plan.din(i):
            seq.append(f"trans{i:04}")
        if plan.body(i) > 0:
            seq.append(f"clip{i:04}_body")
    return seq


def _concat_wav(files: list[Path], out: Path) -> int:
    """PCM WAV fayllarni namunama-namuna ulaydi (xotira — 1 MB bufer). Namunalar sonini qaytaradi."""
    total = 0
    tmp = out.with_suffix(".part.wav")
    with wave.open(str(tmp), "wb") as dst:
        dst.setnchannels(2)
        dst.setsampwidth(2)
        dst.setframerate(SAMPLE_RATE)
        for f in files:
            with wave.open(str(f), "rb") as src:
                if (src.getnchannels(), src.getsampwidth(), src.getframerate()) != (2, 2, SAMPLE_RATE):
                    raise RuntimeError(f"Kutilmagan audio formati: {f.name}")
                while True:
                    chunk = src.readframes(262144)
                    if not chunk:
                        break
                    dst.writeframesraw(chunk)
                    total += len(chunk) // 4
    os.replace(tmp, out)
    return total


def render(spec: MontageSpec, out_path: Path, on_progress: Callable[[float, str], None] | None = None) -> dict:
    if not spec.clips:
        raise ValueError("Montaj uchun kamida bitta klip kerak")
    with _lock_for(spec_key(spec)):
        return _render(spec, out_path, on_progress)


def _render(spec: MontageSpec, out_path: Path, on_progress: Callable[[float, str], None] | None) -> dict:
    if not ffmpeg_available():
        raise RuntimeError("FFmpeg topilmadi. `pip install imageio-ffmpeg` buyrug'ini bajaring.")
    if not spec.clips:
        raise ValueError("Montaj uchun kamida bitta klip kerak")
    size = tuple(spec.size) if spec.size else FORMATS.get(spec.fmt, FORMATS["long"])
    progress = on_progress or (lambda *_: None)

    durations, voices = [], []
    for c in spec.clips:
        if c.kind == "image":
            durations.append(float(c.duration or 4.0))
        else:
            durations.append(float(c.duration) if c.duration else probe_duration(c.path))
        voices.append(probe_duration(c.audio) if c.audio else 0.0)
    plan = plan_timeline(durations, [c.transition for c in spec.clips], voices)
    cues = subtitle_cues(plan, [c.caption for c in spec.clips], spec.fmt)

    warnings: list[str] = []
    burn = bool(spec.burn_subtitles and cues)
    if burn and not ffmpeg_utils.has_filter("subtitles"):
        burn = False
        warnings.append("Bu FFmpeg yig'masida `subtitles` filtri yo'q: subtitr videoga yozilmadi, .srt alohida saqlandi.")

    ws = _Workspace(spec_key(spec))
    if burn:
        fonts_dir()
        (ws.dir / "subs.srt").write_text(srt_text(cues, fonts=True, fmt=spec.fmt), encoding="utf-8")

    n = len(spec.clips)
    steps = n + sum(1 for i in range(1, n) if plan.din(i)) + 1
    done = 0
    for i, clip in enumerate(spec.clips):
        progress(0.05 + 0.85 * done / steps, f"Klip {i + 1}/{n} tayyorlanmoqda")
        _prepare_clip(ws, i, clip, plan, size, spec.fmt, burn)
        done += 1
        if i > 0 and plan.din(i):
            _prepare_transition(ws, i, plan, spec.fmt, burn)
            done += 1
        if i > 0:  # dum va bosh faqat o'tish uchun kerak edi — joyni bo'shatamiz
            for part in (f"clip{i - 1:04}_tail", f"clip{i:04}_head"):
                for ext in ("mp4", "wav"):
                    (ws.dir / f"{part}.{ext}").unlink(missing_ok=True)

    progress(0.9, "Bo'laklar ulanmoqda")
    seq = _sequence(plan)
    (ws.dir / "video.txt").write_text("".join(f"file '{s}.mp4'\n" for s in seq), encoding="utf-8")
    samples = _concat_wav([ws.dir / f"{s}.wav" for s in seq], ws.dir / "track.wav")
    if samples != plan.total * SPF:
        raise RuntimeError(f"Audio uzunligi mos emas: {samples} != {plan.total * SPF}")

    total_s = plan.total / FPS
    args = ["-f", "concat", "-safe", "0", "-i", "video.txt", "-i", "track.wav"]
    if spec.audio_path and spec.audio_mode == "replace":
        args += ["-i", str(spec.audio_path)]
        afilter = f"[2:a]{AFMT},apad,atrim=end_sample={plan.total * SPF}[aout]"
    elif spec.audio_path:
        args += ["-stream_loop", "-1", "-i", str(spec.audio_path)]
        fade_st = max(0.0, total_s - 2.0)
        afilter = (f"[2:a]{AFMT},volume={spec.audio_volume},atrim=end_sample={plan.total * SPF},"
                   f"afade=t=out:st={fade_st:.3f}:d=2[bg];"
                   "[1:a][bg]amix=inputs=2:duration=first:normalize=0:dropout_transition=0[aout]")
    else:
        afilter = "[1:a]anull[aout]"
    if spec.audio_path:
        progress(0.93, "Audio qo'shilmoqda")
    args += ["-filter_complex", afilter, "-map", "0:v", "-map", "[aout]", "-c:v", "copy",
             "-c:a", "aac", "-b:a", "192k", "-ar", str(SAMPLE_RATE), "-movflags", "+faststart",
             "-t", f"{total_s:.6f}", "film.part.mp4"]
    _run(args, cwd=ws.dir)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(ws.dir / "film.part.mp4"), str(out_path))
    plain = srt_text(cues)
    srt_out = out_path.with_suffix(".srt")
    if plain.strip():
        srt_out.write_text(plain, encoding="utf-8")
    reused = ws.reused
    shutil.rmtree(ws.dir, ignore_errors=True)

    progress(1.0, "Tayyor")
    info = {
        "duration": round(probe_duration(out_path), 2),
        "expected_duration": round(total_s, 3),
        "frames": plan.total,
        "width": size[0], "height": size[1],
        "srt": srt_out.name if plain.strip() else None,
        "subtitles_burned": burn,
        "extended_clips": plan.extended,
        "reused_parts": reused,
    }
    if warnings:
        info["warnings"] = warnings
    return info
