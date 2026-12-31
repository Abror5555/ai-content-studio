"""Studiya: ssenariy -> sahnalar (rasm, ovoz, video) -> to'liq tayyorlash va montaj.

Ikki yo'l:
  * auto   — tanlangan modellar har bir sahna uchun rasm/video va diktor ovozini yaratadi;
  * manual — model faqat ssenariy yozadi, rasm/video va ovozni foydalanuvchi o'zi yuklaydi.
Kalit yo'q provayderlar demo rejimida ishlaydi (namunaviy rasm, jim ovoz, oddiy video).

Har pullik amal — vazifaning alohida qadami (`ctx.step`). Server qayta yoqilsa, vazifa to'xtagan sahnadan
davom etadi: tayyor qadamlar qayta to'lanmaydi, Seedance'ga yuborilgan vazifa esa kutishda davom etadi.

Qahramonlar: har biriga namuna rasm (`ref_asset_id`). Sahna rasmi yaratilganda shu sahnadagi qahramonlarning
namunalari rasm modeliga kirish sifatida beriladi. Rasmdan video: sahna kadri videoning birinchi kadri bo'ladi.
Pullik ishdan oldin narx taxmini (`estimates.py`): tasdiqsiz 409, oxirida sarflangan summa.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException

from .. import estimates, jobs, models, projects, storage
from ..schemas import CharacterRefRequest, ProduceRequest, ProjectUpdate, SceneAction, ScriptRequest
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
    ids = {project.get("output_asset_id")} | {c.get("ref_asset_id") for c in project.get("characters", [])}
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


# --- qahramonlar ---------------------------------------------------------------------------------------

def _character_prompt(project: dict, char: dict) -> str:
    style = project.get("style_guide", "")
    return (f"Character reference sheet of {char['name']}: {char.get('description', '')}. "
            "Full body, front view, neutral pose, centred, plain white background, even lighting. "
            "No text, letters or logos." + (f"\n\nVisual style: {style}" if style else ""))


def _scene_characters(project: dict, scene: dict) -> list[dict]:
    """Sahnadagi qahramonlar: ssenariydagi ro'yxat, u bo'sh bo'lsa — nomi matnda uchraganlar."""
    chars = project.get("characters", [])
    names = {n.strip().lower() for n in scene.get("characters") or [] if n}
    if not names:
        text = " ".join(scene.get(k, "") for k in ("image_prompt", "video_prompt", "narration")).lower()
        names = {c["name"].strip().lower() for c in chars if c.get("name") and c["name"].strip().lower() in text}
    return [c for c in chars if c.get("name", "").strip().lower() in names]


def _ref_bytes(project: dict, scene: dict, role: str) -> list[bytes]:
    spec = models.get(models.resolve(role))
    limit = int((spec.extra if spec else {}).get("max_refs", 8))
    out = []
    for c in _scene_characters(project, scene):
        aid = c.get("ref_asset_id")
        if aid and storage.get(aid):
            out.append(storage.path_of(aid).read_bytes())
    return out[:limit]


def _make_character_ref(project: dict, index: int, provider: str) -> dict:
    char = project["characters"][index]
    prompt = _character_prompt(project, char)
    imgs, demo = images.generate(prompt, provider=provider, aspect_ratio="9:16", n=1)
    asset = storage.save_bytes(imgs[0], "png", source="demo" if demo else provider, prompt=prompt,
                               meta={"project": project["id"], "character": char["name"], "demo": demo})
    projects.update_character(project["id"], index, ref_asset_id=asset["id"])
    return {"asset_id": asset["id"], "demo": demo}


# --- bitta sahna amallari (qadam ichida chaqiriladi) ------------------------------------------------------

def _make_image(project: dict, scene: dict, provider: str) -> dict:
    prompt = _image_prompt(project, scene)
    refs = _ref_bytes(project, scene, f"image.{provider}")
    if refs:
        prompt += ("\n\nKeep every character exactly as in the attached reference images "
                   "(face, body, clothes, colours).")
    imgs, demo = images.generate(prompt, provider=provider, aspect_ratio=_aspect(project), n=1, refs=refs or None)
    asset = storage.save_bytes(imgs[0], "png", source="demo" if demo else provider, prompt=prompt,
                               meta={"project": project["id"], "scene": scene["id"], "demo": demo,
                                     "character_refs": len(refs)})
    projects.update_scene(project["id"], scene["id"], image_asset_id=asset["id"])
    return {"asset_id": asset["id"], "demo": demo, "refs": len(refs)}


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
                on_progress=None, first_frame_id: str | None = None) -> dict:
    prompt = _video_prompt(project, scene)
    first = storage.path_of(first_frame_id).read_bytes() if first_frame_id and storage.get(first_frame_id) else None
    refs = None
    if not first and video_providers.normalize(provider) == "omni":
        refs = _ref_bytes(project, scene, "video.omni") or None
    data, demo = video_providers.generate(provider, prompt, aspect_ratio=_aspect(project), duration=seconds,
                                          resolution=resolution, first_frame=first, refs=refs,
                                          on_progress=on_progress, on_submitted=sctx.set_external,
                                          task_id=sctx.external_id)
    asset = storage.save_bytes(data, "mp4", source="demo" if demo else provider, prompt=prompt,
                               meta={"project": project["id"], "scene": scene["id"], "demo": demo,
                                     "first_frame": first_frame_id if first else None})
    projects.update_scene(project["id"], scene["id"], video_asset_id=asset["id"])
    return {"asset_id": asset["id"], "demo": demo, "first_frame": bool(first)}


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


# --- reja: qaysi pullik qadamlar bajariladi (taxmin va ijro uchun bir xil qoida) ------------------------

def _scene_needs(sc: dict, req: ProduceRequest) -> dict:
    regen = req.regenerate
    voice = (req.voice_provider != "none" and bool((sc.get("narration") or "").strip())
             and (regen or not sc.get("audio_asset_id")))
    video = req.video_provider != "none" and (regen or not sc.get("video_asset_id"))
    if req.video_provider != "none":
        image = video and req.image_to_video and (regen or not sc.get("image_asset_id"))
    else:
        image = regen or not sc.get("image_asset_id")
    return {"voice": voice, "image": image, "video": video}


def _characters_needed(project: dict, scenes_needing_image: list[dict]) -> list[int]:
    wanted = set()
    for sc in scenes_needing_image:
        wanted |= {c["name"].strip().lower() for c in _scene_characters(project, sc)}
    return [i for i, c in enumerate(project.get("characters", []))
            if c.get("name", "").strip().lower() in wanted and not (c.get("ref_asset_id") and storage.get(c["ref_asset_id"]))]


def _video_seconds(sc: dict, voice_seconds: float | None = None) -> float:
    if voice_seconds is None:
        voice_seconds = _audio_seconds(sc.get("audio_asset_id"))
    return max(float(sc.get("duration_seconds") or 6), voice_seconds + VOICE_PAD if voice_seconds else 0)


def _produce_estimate(project: dict, req: ProduceRequest) -> list[estimates.Item]:
    items: list[estimates.Item] = []
    if req.mode != "auto":
        return items
    needs = [(sc, _scene_needs(sc, req)) for sc in project["scenes"]]
    if req.character_refs:
        for idx in _characters_needed(project, [sc for sc, nd in needs if nd["image"]]):
            ch = project["characters"][idx]
            items.append(estimates.image(f"character:{idx}:ref", f"Qahramon namunasi: {ch['name']}", req.image_provider,
                                         aspect_ratio="9:16", prompt=_character_prompt(project, ch)))
    for i, (sc, nd) in enumerate(needs):
        sid = sc["id"]
        if nd["voice"]:
            items.append(estimates.voice(f"scene:{sid}:voice", f"{i + 1}-sahna: ovoz", req.voice_provider, sc["narration"]))
        if nd["image"]:
            items.append(estimates.image(f"scene:{sid}:image", f"{i + 1}-sahna: rasm", req.image_provider,
                                         aspect_ratio=_aspect(project), prompt=_image_prompt(project, sc)))
        if nd["video"]:
            vs = estimates.voice_seconds(sc["narration"]) if nd["voice"] else None
            items.append(estimates.video(f"scene:{sid}:video", f"{i + 1}-sahna: video", req.video_provider,
                                         seconds=_video_seconds(sc, vs), resolution=req.resolution))
    return items


def _scene_estimate(project: dict, scene: dict, what: str, req: SceneAction) -> list[estimates.Item]:
    i = scene.get("index", 0) + 1
    if what == "image":
        return [estimates.image(f"scene:{scene['id']}:image", f"{i}-sahna: rasm", req.image_provider,
                                aspect_ratio=_aspect(project), prompt=_image_prompt(project, scene))]
    if what == "voice":
        return [estimates.voice(f"scene:{scene['id']}:voice", f"{i}-sahna: ovoz", req.voice_provider,
                                scene.get("narration") or "")]
    items = []
    if req.image_to_video and not (scene.get("image_asset_id") and storage.get(scene["image_asset_id"])):
        items.append(estimates.image(f"scene:{scene['id']}:image", f"{i}-sahna: birinchi kadr", req.image_provider,
                                     aspect_ratio=_aspect(project), prompt=_image_prompt(project, scene)))
    items.append(estimates.video(f"scene:{scene['id']}:video", f"{i}-sahna: video", req.video_provider,
                                 seconds=max(scene.get("duration_seconds", 6), _audio_seconds(scene.get("audio_asset_id"))),
                                 resolution=req.resolution))
    return items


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
    return {"project": _view(project), "demo": project["demo"], "cost": jobs.cost_summary(ctx.job_id)}


@jobs.runner("character")
def run_character(ctx: jobs.JobContext, params: dict) -> dict:
    pid, idx, provider = params["pid"], params["index"], params["image_provider"]
    project = projects.get(pid)
    if not project or not 0 <= idx < len(project.get("characters", [])):
        raise ValueError("Qahramon topilmadi")
    ctx.progress(0.2, "Qahramon namunasi chizilmoqda")
    out = ctx.step(f"character:{idx}:ref", lambda s: _make_character_ref(project, idx, provider), kind="image",
                   provider=provider)
    if out.get("asset_id") and storage.get(out["asset_id"]):
        projects.update_character(pid, idx, ref_asset_id=out["asset_id"])
    return {"asset": storage.get(out["asset_id"]), "demo": out.get("demo", False),
            "project": _view(projects.get(pid)), "cost": jobs.cost_summary(ctx.job_id)}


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
        first = scene.get("image_asset_id") if scene.get("image_asset_id") and storage.get(scene["image_asset_id"]) else None
        if req.image_to_video and (not first or ctx.step_output(f"scene:{sid}:image")):
            ctx.progress(0.05, "Birinchi kadr chizilmoqda")
            img = ctx.step(f"scene:{sid}:image", lambda s: _make_image(project, scene, req.image_provider),
                           kind="image", provider=req.image_provider)
            first = _apply(pid, sid, "image_asset_id", img)
        seconds = max(scene.get("duration_seconds", 6), _audio_seconds(scene.get("audio_asset_id")))
        out = ctx.step(key, lambda s: _make_video(project, scene, req.video_provider, req.resolution, seconds, s,
                                                  ctx.progress, first if req.image_to_video else None),
                       kind="video", provider=req.video_provider)
        field = "video_asset_id"
    aid = _apply(pid, sid, field, out)
    return {"asset": storage.get(aid), "demo": out.get("demo", False), "project": _view(projects.get(pid)),
            "cost": jobs.cost_summary(ctx.job_id)}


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
        needs = {sc["id"]: _scene_needs(sc, req) for sc in scenes}
        if req.character_refs:
            todo = _characters_needed(project, [sc for sc in scenes if needs[sc["id"]]["image"]])
            todo += [i for i in range(len(project.get("characters", [])))
                     if i not in todo and ctx.step_output(f"character:{i}:ref")]
            for k, idx in enumerate(sorted(todo)):
                ctx.progress(0.05 * k / max(1, len(todo)), f"Qahramon namunasi {k + 1}/{len(todo)}")
                out = ctx.step(f"character:{idx}:ref",
                               lambda s, idx=idx: _make_character_ref(project, idx, req.image_provider),
                               kind="image", provider=req.image_provider)
                if out.get("asset_id") and storage.get(out["asset_id"]):
                    projects.update_character(pid, idx, ref_asset_id=out["asset_id"])
                used_demo |= bool(out.get("demo"))
            project = projects.get(pid)  # namunalar bilan
        for i, sc in enumerate(scenes):
            sid, base, step = sc["id"], 0.05 + 0.75 * i / n, 0.75 / n
            nd = needs[sid]
            ctx.progress(base, f"Sahna {i + 1}/{n}: ovoz")
            if nd["voice"] or ctx.step_output(f"scene:{sid}:voice"):
                out = ctx.step(f"scene:{sid}:voice",
                               lambda s, sc=sc: _make_voice(project, sc, req.voice_provider, req.voice, req.voice_style),
                               kind="voice", provider=req.voice_provider)
                sc["audio_asset_id"] = _apply(pid, sid, "audio_asset_id", out) or sc.get("audio_asset_id")
                used_demo |= bool(out.get("demo"))
            if nd["image"] or ctx.step_output(f"scene:{sid}:image"):
                ctx.progress(base + step * 0.2, f"Sahna {i + 1}/{n}: rasm")
                out = ctx.step(f"scene:{sid}:image", lambda s, sc=sc: _make_image(project, sc, req.image_provider),
                               kind="image", provider=req.image_provider)
                sc["image_asset_id"] = _apply(pid, sid, "image_asset_id", out)
                used_demo |= bool(out.get("demo"))
            if nd["video"] or ctx.step_output(f"scene:{sid}:video"):
                seconds = _video_seconds(sc)
                first = sc.get("image_asset_id") if req.image_to_video else None

                def sub(p: float, msg: str, base=base, step=step, i=i):
                    ctx.progress(base + step * (0.3 + 0.7 * p), f"Sahna {i + 1}/{n}: video — {msg}")
                ctx.progress(base + step * 0.3, f"Sahna {i + 1}/{n}: video")
                out = ctx.step(f"scene:{sid}:video",
                               lambda s, sc=sc, seconds=seconds, sub=sub, first=first: _make_video(
                                   project, sc, req.video_provider, req.resolution, seconds, s, sub, first),
                               kind="video", provider=req.video_provider)
                sc["video_asset_id"] = _apply(pid, sid, "video_asset_id", out)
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
    return {"asset": storage.get(result["asset"]["id"]), "project": _view(fresh), "demo": fresh["demo"],
            "cost": jobs.cost_summary(ctx.job_id)}


# --- endpointlar ------------------------------------------------------------

def _gate(items: list[estimates.Item], req) -> dict:
    """Yopilgan model (ModelUnavailable) main.py dagi umumiy ishlovchida 409 bo'ladi."""
    return estimates.gate(items, req.approved_usd, req.dry_run)


@router.post("/script")
def create_script(req: ScriptRequest):
    """Ssenariy yozish (fon vazifasi). Natijada yangi loyiha qaytadi."""
    est = _gate([script.estimate_script(req.topic, provider=req.provider, fmt=req.format,
                                        target_seconds=req.target_seconds, content_language=req.content_language,
                                        audience=req.audience, genre=req.genre, style=req.style,
                                        max_scene_seconds=req.max_scene_seconds)], req)
    if req.dry_run:
        return {"estimate": est}
    params = req.model_dump()
    return {"job": jobs.start("script", params, title=req.topic[:80], **estimates.job_extra(est, req.approved_usd)),
            "estimate": est}


@router.get("/projects")
def list_projects():
    return {"projects": projects.list_projects()}


@router.get("/projects/{pid}")
def get_project(pid: str):
    return _view(_project(pid))


def _check_asset(aid: str | None, kinds: tuple[str, ...]) -> None:
    if aid:
        a = storage.get(aid)
        if not a:
            raise HTTPException(400, f"Fayl topilmadi: {aid}")
        if a["kind"] not in kinds:
            raise HTTPException(400, f"Fayl turi mos emas ({a['kind']}): {aid}")


@router.put("/projects/{pid}")
def update_project(pid: str, req: ProjectUpdate):
    project = _project(pid)
    if req.title is not None:
        project["title"] = req.title
    if req.description is not None:
        project["description"] = req.description
    if req.style_guide is not None:
        project["style_guide"] = req.style_guide
    if req.characters is not None:
        names = [c.name.strip().lower() for c in req.characters]
        if len(set(names)) != len(names):
            raise HTTPException(400, "Qahramonlar nomi takrorlanmasligi kerak")
        for c in req.characters:
            _check_asset(c.ref_asset_id, ("image",))
        project["characters"] = [c.model_dump() for c in req.characters]
    if req.scenes is not None:
        for sc in req.scenes:
            for key in ("image_asset_id", "audio_asset_id", "video_asset_id"):
                _check_asset(getattr(sc, key), ("image", "audio", "video"))
        project["scenes"] = [sc.model_dump() for sc in req.scenes]
    project.pop("assets", None)
    return _view(projects.save(project))


@router.delete("/projects/{pid}")
def delete_project(pid: str):
    if not projects.delete(pid):
        raise HTTPException(404, "Loyiha topilmadi")
    return {"ok": True}


@router.post("/projects/{pid}/characters/{index}/ref")
def character_ref(pid: str, index: int, req: CharacterRefRequest):
    """Qahramon uchun namuna rasm yaratadi (oq fon, to'liq bo'y). Yuklangan rasmni PUT /projects bilan qo'ying."""
    project = _project(pid)
    chars = project.get("characters", [])
    if not 0 <= index < len(chars):
        raise HTTPException(404, "Qahramon topilmadi")
    est = _gate([estimates.image(f"character:{index}:ref", f"Qahramon namunasi: {chars[index]['name']}",
                                 req.image_provider, aspect_ratio="9:16",
                                 prompt=_character_prompt(project, chars[index]))], req)
    if req.dry_run:
        return {"estimate": est}
    params = {"pid": pid, "index": index, "image_provider": req.image_provider}
    job = jobs.start("character", params, title=f"{project['title'][:50]} · {chars[index]['name']}",
                     **estimates.job_extra(est, req.approved_usd))
    return {"job": job, "estimate": est}


@router.post("/projects/{pid}/scenes/{sid}/{what}")
def scene_generate(pid: str, sid: str, what: str, req: SceneAction):
    """Bitta sahna uchun rasm (`image`), ovoz (`voice`) yoki video (`video`) yaratadi."""
    if what not in ("image", "voice", "video"):
        raise HTTPException(404, "Noma'lum amal")
    project = _project(pid)
    scene = _scene(project, sid)
    if what == "voice" and not (scene.get("narration") or "").strip():
        raise HTTPException(400, "Sahnada diktor matni yo'q")
    est = _gate(_scene_estimate(project, scene, what, req), req)
    if req.dry_run:
        return {"estimate": est}
    params = {"pid": pid, "sid": sid, "what": what, "req": req.model_dump()}
    job = jobs.start("scene", params, kind=f"scene-{what}", title=f"{project['title'][:50]} · {what}",
                     **estimates.job_extra(est, req.approved_usd))
    return {"job": job, "estimate": est}


@router.post("/projects/{pid}/produce")
def produce(pid: str, req: ProduceRequest):
    """"To'liq tayyorlash": yetishmayotgan rasm/ovoz/videoni yaratadi va filmni montaj qiladi.

    Avval narx taxmini: `dry_run=true` faqat taxminni qaytaradi; pullik ish tasdiqsiz bo'lsa 409.
    """
    project = _project(pid)
    if not project["scenes"]:
        raise HTTPException(400, "Loyihada sahna yo'q")
    if req.mode == "manual":
        missing = [str(i + 1) for i, sc in enumerate(project["scenes"])
                   if not (sc.get("video_asset_id") or sc.get("image_asset_id"))]
        if missing:
            raise HTTPException(400, "Qo'lda rejimda har bir sahnaga rasm yoki video yuklang. "
                                     f"Yetishmayotgan sahnalar: {', '.join(missing)}")
    est = _gate(_produce_estimate(project, req), req)
    if req.dry_run:
        return {"estimate": est}
    params = {"pid": pid, "req": req.model_dump()}
    job = jobs.start("produce", params, title=project["title"][:80] or "Film",
                     **estimates.job_extra(est, req.approved_usd))
    return {"job": job, "estimate": est}
