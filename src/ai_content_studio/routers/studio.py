"""Studiya: ssenariy -> sahnalar (rasm, ovoz, video) -> to'liq tayyorlash va montaj.

Ikki yo'l:
  * auto   — tanlangan modellar har bir sahna uchun rasm/video va diktor ovozini yaratadi;
  * manual — model faqat ssenariy yozadi, rasm/video va ovozni foydalanuvchi o'zi yuklaydi.
Kalit yo'q provayderlar demo rejimida ishlaydi (namunaviy rasm, jim ovoz, oddiy video).

Har pullik amal — vazifaning alohida qadami (`ctx.step`). Server qayta yoqilsa, vazifa to'xtagan sahnadan
davom etadi: tayyor qadamlar qayta to'lanmaydi, Seedance'ga yuborilgan vazifa esa kutishda davom etadi.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from .. import jobs, projects, storage
from ..schemas import ProduceRequest, ProjectUpdate, SceneAction, ScriptRequest
from ..services import images, script, tts, video_providers
from ..services.montage import probe_duration
from .montage import render_clips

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


# --- bitta sahna amallari (qadam ichida chaqiriladi) ------------------------------------------------------

def _make_image(project: dict, scene: dict, provider: str) -> dict:
    prompt = _image_prompt(project, scene)
    imgs, demo = images.generate(prompt, provider=provider, aspect_ratio=_aspect(project), n=1)
    asset = storage.save_bytes(imgs[0], "png", source="demo" if demo else provider, prompt=prompt,
                               meta={"project": project["id"], "scene": scene["id"], "demo": demo})
    projects.update_scene(project["id"], scene["id"], image_asset_id=asset["id"])
    return {"asset_id": asset["id"], "demo": demo}


def _make_voice(project: dict, scene: dict, provider: str, voice: str, style: str) -> dict:
    text = (scene.get("narration") or "").strip()
    if not text:
        return {"asset_id": None, "demo": False}
    data, demo = tts.synthesize(text, provider=provider, voice=voice, style=style)
    asset = storage.save_bytes(data, "mp3", source="demo" if demo else f"{provider}-tts", prompt=text,
                               meta={"project": project["id"], "scene": scene["id"], "voice": voice, "demo": demo})
    projects.update_scene(project["id"], scene["id"], audio_asset_id=asset["id"])
    return {"asset_id": asset["id"], "demo": demo}


def _make_video(project: dict, scene: dict, provider: str, resolution: str, seconds: float, sctx: jobs.StepContext,
                on_progress=None) -> dict:
    prompt = _video_prompt(project, scene)
    data, demo = video_providers.generate(provider, prompt, aspect_ratio=_aspect(project), duration=seconds,
                                          resolution=resolution, on_progress=on_progress,
                                          on_submitted=sctx.set_external, task_id=sctx.external_id)
    asset = storage.save_bytes(data, "mp4", source="demo" if demo else provider, prompt=prompt,
                               meta={"project": project["id"], "scene": scene["id"], "demo": demo})
    projects.update_scene(project["id"], scene["id"], video_asset_id=asset["id"])
    return {"asset_id": asset["id"], "demo": demo}


def _apply(pid: str, sid: str, field: str, out: dict | None) -> str | None:
    """Qadam natijasini sahnaga (qayta) yozadi: qadam bajarilgan, lekin sahna yangilanmay qolgan bo'lsa ham."""
    aid = (out or {}).get("asset_id")
    if aid and storage.get(aid):
        projects.update_scene(pid, sid, **{field: aid})
    return aid


def _audio_seconds(asset_id: str | None) -> float:
    if not asset_id or not storage.get(asset_id):
        return 0.0
    try:
        return probe_duration(storage.path_of(asset_id))
    except Exception:  # noqa: BLE001
        return 0.0


# --- vazifa ijrochilari (davom ettirish mumkin) ---------------------------------------------------------

@jobs.runner("script")
def run_script(ctx: jobs.JobContext, params: dict) -> dict:
    ctx.progress(0.1, "Ssenariy yozilmoqda")
    plan = ctx.step("script", lambda s: script.write_script(
        params["topic"], provider=params["provider"], fmt=params["format"], target_seconds=params["target_seconds"],
        content_language=params["content_language"], audience=params["audience"], genre=params["genre"],
        style=params["style"], max_scene_seconds=params["max_scene_seconds"]), kind="script",
        provider=params["provider"])
    made = ctx.step("project", lambda s: {"project_id": projects.create(plan, params)["id"]}, kind="project")
    project = projects.get(made["project_id"])
    return {"project": _view(project), "demo": project["demo"]}


@jobs.runner("scene")
def run_scene(ctx: jobs.JobContext, params: dict) -> dict:
    pid, sid, what, req = params["pid"], params["sid"], params["what"], SceneAction(**params["req"])
    project = projects.get(pid)
    if not project:
        raise ValueError("Loyiha topilmadi")
    scene = next((s for s in project["scenes"] if s["id"] == sid), None)
    if not scene:
        raise ValueError("Sahna topilmadi")
    key = f"scene:{sid}:{what}"
    if what == "image":
        out = ctx.step(key, lambda s: _make_image(project, scene, req.image_provider), kind="image",
                       provider=req.image_provider)
        field = "image_asset_id"
    elif what == "voice":
        out = ctx.step(key, lambda s: _make_voice(project, scene, req.voice_provider, req.voice, req.voice_style),
                       kind="voice", provider=req.voice_provider)
        if not out.get("asset_id"):
            raise ValueError("Sahnada diktor matni yo'q")
        field = "audio_asset_id"
    else:
        seconds = max(scene.get("duration_seconds", 6), _audio_seconds(scene.get("audio_asset_id")))
        out = ctx.step(key, lambda s: _make_video(project, scene, req.video_provider, req.resolution, seconds, s,
                                                  ctx.progress), kind="video", provider=req.video_provider)
        field = "video_asset_id"
    aid = _apply(pid, sid, field, out)
    return {"asset": storage.get(aid), "demo": out.get("demo", False), "project": _view(projects.get(pid))}


@jobs.runner("produce")
def run_produce(ctx: jobs.JobContext, params: dict) -> dict:
    pid, req = params["pid"], ProduceRequest(**params["req"])
    project = projects.get(pid)
    if not project:
        raise ValueError("Loyiha topilmadi")
    scenes = project["scenes"]
    n = len(scenes)
    used_demo = False
    if req.mode == "auto":
        for i, sc in enumerate(scenes):
            sid, base, step = sc["id"], 0.8 * i / n, 0.8 / n
            ctx.progress(base, f"Sahna {i + 1}/{n}: ovoz")
            if req.voice_provider != "none" and (req.regenerate or not sc.get("audio_asset_id")
                                                 or ctx.step_output(f"scene:{sid}:voice")):
                out = ctx.step(f"scene:{sid}:voice",
                               lambda s, sc=sc: _make_voice(project, sc, req.voice_provider, req.voice, req.voice_style),
                               kind="voice", provider=req.voice_provider)
                sc["audio_asset_id"] = _apply(pid, sid, "audio_asset_id", out) or sc.get("audio_asset_id")
                used_demo |= bool(out.get("demo"))
            if req.video_provider != "none":
                if req.regenerate or not sc.get("video_asset_id") or ctx.step_output(f"scene:{sid}:video"):
                    seconds = max(sc.get("duration_seconds", 6), _audio_seconds(sc.get("audio_asset_id")) + VOICE_PAD)

                    def sub(p: float, msg: str, base=base, step=step, i=i):
                        ctx.progress(base + step * (0.3 + 0.7 * p), f"Sahna {i + 1}/{n}: video — {msg}")
                    ctx.progress(base + step * 0.3, f"Sahna {i + 1}/{n}: video")
                    out = ctx.step(f"scene:{sid}:video",
                                   lambda s, sc=sc, seconds=seconds, sub=sub: _make_video(
                                       project, sc, req.video_provider, req.resolution, seconds, s, sub),
                                   kind="video", provider=req.video_provider)
                    sc["video_asset_id"] = _apply(pid, sid, "video_asset_id", out)
                    used_demo |= bool(out.get("demo"))
            elif req.regenerate or not sc.get("image_asset_id") or ctx.step_output(f"scene:{sid}:image"):
                ctx.progress(base + step * 0.4, f"Sahna {i + 1}/{n}: rasm")
                out = ctx.step(f"scene:{sid}:image", lambda s, sc=sc: _make_image(project, sc, req.image_provider),
                               kind="image", provider=req.image_provider)
                sc["image_asset_id"] = _apply(pid, sid, "image_asset_id", out)
                used_demo |= bool(out.get("demo"))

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
    result = ctx.step("montage", lambda s: render_clips(
        clips=clips, fmt=project.get("settings", {}).get("format", "long"), audio_asset_id=req.music_asset_id,
        audio_mode="music", audio_volume=req.music_volume, burn_subtitles=req.burn_subtitles,
        title=project["title"], on_progress=lambda p, m: ctx.progress(0.8 + 0.2 * p, m)), kind="montage")
    fresh = projects.get(pid)
    fresh["output_asset_id"] = result["asset"]["id"]
    fresh["demo"] = bool(fresh.get("demo") or used_demo)
    projects.save(fresh)
    return {"asset": storage.get(result["asset"]["id"]), "project": _view(fresh), "demo": fresh["demo"]}


# --- endpointlar ------------------------------------------------------------

@router.post("/script")
def create_script(req: ScriptRequest):
    """Ssenariy yozish (fon vazifasi). Natijada yangi loyiha qaytadi."""
    params = req.model_dump()
    return {"job": jobs.start("script", params, title=req.topic[:80])}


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
    _scene(project, sid)
    params = {"pid": pid, "sid": sid, "what": what, "req": req.model_dump()}
    return {"job": jobs.start("scene", params, kind=f"scene-{what}", title=f"{project['title'][:50]} · {what}")}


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
    params = {"pid": pid, "req": req.model_dump()}
    return {"job": jobs.start("produce", params, title=project["title"][:80] or "Film")}
