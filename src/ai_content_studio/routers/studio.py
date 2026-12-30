"""Studiya: ssenariy -> sahnalar (rasm, ovoz, video) -> to'liq tayyorlash va montaj.

Ikki yo'l:
  * auto   — tanlangan modellar har bir sahna uchun rasm/video va diktor ovozini yaratadi;
  * manual — model faqat ssenariy yozadi, rasm/video va ovozni foydalanuvchi o'zi yuklaydi.
Kalit yo'q provayderlar demo rejimida ishlaydi (namunaviy rasm, jim ovoz, oddiy video).
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from .. import jobs, projects, storage
from ..schemas import ProduceRequest, ProjectUpdate, SceneAction, ScriptRequest
from ..services import images, script, tts, video_providers
from ..services.montage import probe_duration
from .montage import start_render

router = APIRouter(prefix="/api/studio", tags=["studio"])

VOICE_PAD = 0.5  # ovozdan keyin sahna qancha davom etadi (soniya)


def _project(pid: str) -> dict:
    p = projects.get(pid)
    if not p:
        raise HTTPException(404, "Loyiha topilmadi")
    return p


def _view(project: dict | None) -> dict | None:
    """Loyihaga u ishlatadigan fayllar ma'lumotini (URL va h.k.) qo'shadi."""
    if not project:
        return project
    ids = {project.get("output_asset_id")}
    for sc in project.get("scenes", []):
        ids |= {sc.get("image_asset_id"), sc.get("audio_asset_id"), sc.get("video_asset_id")}
    project = dict(project)
    project["assets"] = {i: a for i in ids if i and (a := storage.get(i))}
    return project


def _scene(project: dict, sid: str) -> dict:
    for sc in project["scenes"]:
        if sc["id"] == sid:
            return sc
    raise HTTPException(404, "Sahna topilmadi")


def _aspect(project: dict) -> str:
    return "9:16" if project.get("settings", {}).get("format") == "short" else "16:9"


def _image_prompt(project: dict, scene: dict) -> str:
    style = project.get("style_guide", "")
    base = scene.get("image_prompt") or scene.get("video_prompt") or scene.get("narration", "")
    return f"{base}\n\nVisual style: {style}" if style and style not in base else base


def _video_prompt(project: dict, scene: dict) -> str:
    style = project.get("style_guide", "")
    base = scene.get("video_prompt") or scene.get("image_prompt") or scene.get("narration", "")
    return f"{base}\n\nVisual style: {style}" if style and style not in base else base


# --- bitta sahna amallari ---------------------------------------------------

def _make_image(project: dict, scene: dict, provider: str) -> tuple[str, bool]:
    prompt = _image_prompt(project, scene)
    imgs, demo = images.generate(prompt, provider=provider, aspect_ratio=_aspect(project), n=1)
    asset = storage.save_bytes(imgs[0], "png", source="demo" if demo else provider, prompt=prompt,
                               meta={"project": project["id"], "scene": scene["id"], "demo": demo})
    projects.update_scene(project["id"], scene["id"], image_asset_id=asset["id"])
    return asset["id"], demo


def _make_voice(project: dict, scene: dict, provider: str, voice: str, style: str) -> tuple[str | None, bool]:
    text = (scene.get("narration") or "").strip()
    if not text:
        return None, False
    data, demo = tts.synthesize(text, provider=provider, voice=voice, style=style)
    asset = storage.save_bytes(data, "mp3", source="demo" if demo else f"{provider}-tts", prompt=text,
                               meta={"project": project["id"], "scene": scene["id"], "voice": voice, "demo": demo})
    projects.update_scene(project["id"], scene["id"], audio_asset_id=asset["id"])
    return asset["id"], demo


def _make_video(project: dict, scene: dict, provider: str, resolution: str, seconds: float,
                on_progress=None) -> tuple[str, bool]:
    prompt = _video_prompt(project, scene)
    data, demo = video_providers.generate(provider, prompt, aspect_ratio=_aspect(project), duration=seconds,
                                          resolution=resolution, on_progress=on_progress)
    asset = storage.save_bytes(data, "mp4", source="demo" if demo else provider, prompt=prompt,
                               meta={"project": project["id"], "scene": scene["id"], "demo": demo})
    projects.update_scene(project["id"], scene["id"], video_asset_id=asset["id"])
    return asset["id"], demo


def _audio_seconds(asset_id: str | None) -> float:
    if not asset_id or not storage.get(asset_id):
        return 0.0
    try:
        return probe_duration(storage.path_of(asset_id))
    except Exception:  # noqa: BLE001
        return 0.0


# --- endpointlar ------------------------------------------------------------

@router.post("/script")
def create_script(req: ScriptRequest):
    """Ssenariy yozish (fon vazifasi). Natijada yangi loyiha qaytadi."""
    settings = req.model_dump(exclude={"topic"})
    settings["topic"] = req.topic

    def run(ctx: jobs.JobContext) -> dict:
        ctx.progress(0.1, "Ssenariy yozilmoqda")
        plan = script.write_script(req.topic, provider=req.provider, fmt=req.format,
                                   target_seconds=req.target_seconds, content_language=req.content_language,
                                   audience=req.audience, genre=req.genre, style=req.style,
                                   max_scene_seconds=req.max_scene_seconds)
        project = projects.create(plan, settings)
        return {"project": _view(project), "demo": project["demo"]}

    return {"job": jobs.submit("script", run, title=req.topic[:80])}


@router.get("/projects")
def list_projects():
    return {"projects": projects.list_projects()}


@router.get("/projects/{pid}")
def get_project(pid: str):
    return _view(_project(pid))


@router.put("/projects/{pid}")
def update_project(pid: str, req: ProjectUpdate):
    project = _project(pid)
    if req.title is not None:
        project["title"] = req.title
    if req.description is not None:
        project["description"] = req.description
    if req.style_guide is not None:
        project["style_guide"] = req.style_guide
    if req.scenes is not None:
        for sc in req.scenes:
            for key in ("image_asset_id", "audio_asset_id", "video_asset_id"):
                aid = getattr(sc, key)
                if aid and not storage.get(aid):
                    raise HTTPException(400, f"Fayl topilmadi: {aid}")
        project["scenes"] = [sc.model_dump() for sc in req.scenes]
    project.pop("assets", None)
    return _view(projects.save(project))


@router.delete("/projects/{pid}")
def delete_project(pid: str):
    if not projects.delete(pid):
        raise HTTPException(404, "Loyiha topilmadi")
    return {"ok": True}


@router.post("/projects/{pid}/scenes/{sid}/{what}")
def scene_generate(pid: str, sid: str, what: str, req: SceneAction):
    """Bitta sahna uchun rasm (`image`), ovoz (`voice`) yoki video (`video`) yaratadi."""
    if what not in ("image", "voice", "video"):
        raise HTTPException(404, "Noma'lum amal")
    project = _project(pid)
    scene = _scene(project, sid)

    def run(ctx: jobs.JobContext) -> dict:
        if what == "image":
            aid, demo = _make_image(project, scene, req.image_provider)
        elif what == "voice":
            aid, demo = _make_voice(project, scene, req.voice_provider, req.voice, req.voice_style)
            if not aid:
                raise ValueError("Sahnada diktor matni yo'q")
        else:
            seconds = max(scene.get("duration_seconds", 6), _audio_seconds(scene.get("audio_asset_id")))
            aid, demo = _make_video(project, scene, req.video_provider, req.resolution, seconds, ctx.progress)
        return {"asset": storage.get(aid), "demo": demo, "project": _view(projects.get(pid))}

    return {"job": jobs.submit(f"scene-{what}", run, title=f"{project['title'][:50]} · {what}")}


class _SubProgress:
    """Montaj progressini umumiy shkalaning bir qismiga joylaydi."""

    def __init__(self, ctx: jobs.JobContext, start: float, span: float):
        self.ctx, self.start, self.span = ctx, start, span
        self.job_id = ctx.job_id

    def progress(self, value: float, message: str = "") -> None:
        self.ctx.progress(self.start + self.span * max(0.0, min(1.0, value)), message)


@router.post("/projects/{pid}/produce")
def produce(pid: str, req: ProduceRequest):
    """"To'liq tayyorlash": yetishmayotgan rasm/ovoz/videoni yaratadi va filmni montaj qiladi."""
    project = _project(pid)
    if not project["scenes"]:
        raise HTTPException(400, "Loyihada sahna yo'q")
    if req.mode == "manual":
        missing = [str(i + 1) for i, sc in enumerate(project["scenes"])
                   if not (sc.get("video_asset_id") or sc.get("image_asset_id"))]
        if missing:
            raise HTTPException(400, "Qo'lda rejimda har bir sahnaga rasm yoki video yuklang. "
                                     f"Yetishmayotgan sahnalar: {', '.join(missing)}")

    def run(ctx: jobs.JobContext) -> dict:
        scenes = projects.get(pid)["scenes"]
        n = len(scenes)
        used_demo = False
        if req.mode == "auto":
            for i, sc in enumerate(scenes):
                base = 0.8 * i / n
                step = 0.8 / n
                ctx.progress(base, f"Sahna {i + 1}/{n}: ovoz")
                if req.voice_provider != "none" and (req.regenerate or not sc.get("audio_asset_id")):
                    aid, demo = _make_voice(project, sc, req.voice_provider, req.voice, req.voice_style)
                    sc["audio_asset_id"] = aid or sc.get("audio_asset_id")
                    used_demo |= demo
                if req.video_provider != "none":
                    if req.regenerate or not sc.get("video_asset_id"):
                        seconds = max(sc.get("duration_seconds", 6), _audio_seconds(sc.get("audio_asset_id")) + VOICE_PAD)

                        def sub(p: float, msg: str, base=base, step=step, i=i):
                            ctx.progress(base + step * (0.3 + 0.7 * p), f"Sahna {i + 1}/{n}: video — {msg}")
                        ctx.progress(base + step * 0.3, f"Sahna {i + 1}/{n}: video")
                        aid, demo = _make_video(project, sc, req.video_provider, req.resolution, seconds, sub)
                        sc["video_asset_id"] = aid
                        used_demo |= demo
                elif req.regenerate or not sc.get("image_asset_id"):
                    ctx.progress(base + step * 0.4, f"Sahna {i + 1}/{n}: rasm")
                    aid, demo = _make_image(project, sc, req.image_provider)
                    sc["image_asset_id"] = aid
                    used_demo |= demo

        ctx.progress(0.8, "Montaj tayyorlanmoqda")
        clips = []
        for sc in scenes:
            visual = sc.get("video_asset_id") or sc.get("image_asset_id")
            if not visual:
                raise ValueError(f"{sc['index'] + 1}-sahnada rasm yoki video yo'q")
            audio_id = sc.get("audio_asset_id") if req.voice_provider != "none" or req.mode == "manual" else None
            seconds = max(float(sc.get("duration_seconds") or 6), _audio_seconds(audio_id) + VOICE_PAD if audio_id else 0)
            caption = sc.get("on_screen_text") or sc.get("narration") or ""
            clips.append({"asset_id": visual, "duration": seconds, "transition": sc.get("transition", "cut"),
                          "caption": caption, "audio_asset_id": audio_id})
        result = start_render(clips=clips, fmt=project.get("settings", {}).get("format", "long"),
                              audio_asset_id=req.music_asset_id, audio_mode="music", audio_volume=req.music_volume,
                              burn_subtitles=req.burn_subtitles, title=project["title"],
                              ctx=_SubProgress(ctx, 0.8, 0.2), inline=True)
        fresh = projects.get(pid)
        fresh["output_asset_id"] = result["asset"]["id"]
        fresh["demo"] = bool(fresh.get("demo") or used_demo)
        projects.save(fresh)
        return {"asset": result["asset"], "project": _view(fresh), "demo": fresh["demo"]}

    return {"job": jobs.submit("produce", run, title=project["title"][:80] or "Film")}
