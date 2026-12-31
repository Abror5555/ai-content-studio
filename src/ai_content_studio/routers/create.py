"""Rasm, video, prompt, reja va metama'lumot endpointlari.

Kalit kiritilmagan provayderlar avtomatik ravishda demo (test) rejimida ishlaydi:
xato o'rniga namunaviy natija qaytadi va javobda `demo: true` bo'ladi.
Pullik so'rovlar avval narx taxminidan o'tadi (`estimates.py`): `dry_run` — faqat taxmin, tasdiqsiz — 409.
"""
from fastapi import APIRouter, HTTPException

from .. import estimates, jobs, models, storage
from ..schemas import (EnhanceRequest, GenerateScenesRequest, ImageRequest, MetadataRequest, PlanRequest, Scene,
                       VideoRequest)
from ..services import images, script, tts, video_providers
from .montage import render_clips

router = APIRouter(prefix="/api", tags=["create"])


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except HTTPException:
        raise
    except models.ModelUnavailable as exc:
        raise HTTPException(409, exc.as_dict()) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"AI xizmati xatosi: {exc}") from exc


def _gate(items: list[estimates.Item], req) -> dict:
    """Yopilgan model (ModelUnavailable) main.py dagi umumiy ishlovchida 409 bo'ladi."""
    return estimates.gate(items, req.approved_usd, req.dry_run)


def _enhance_item(req, target: str) -> list[estimates.Item]:
    if not req.enhance:
        return []
    return [script.estimate_enhance(req.prompt, target=target, content_language=req.content_language,
                                    style=getattr(req, "style", ""), provider=req.text_provider)]


@router.post("/prompts/enhance")
def enhance(req: EnhanceRequest):
    est = _gate([script.estimate_enhance(req.idea, target=req.target, content_language=req.content_language,
                                         style=req.style, provider=req.provider)], req)
    if req.dry_run:
        return {"estimate": est}
    return _call(script.enhance_prompt, req.idea, target=req.target, content_language=req.content_language,
                 style=req.style, provider=req.provider)


@router.post("/images/generate")
def generate_image(req: ImageRequest):
    est = _gate(_enhance_item(req, "image") + [estimates.image("image", "Rasm", req.provider,
                                                               aspect_ratio=req.aspect_ratio, prompt=req.prompt,
                                                               n=req.n)], req)
    if req.dry_run:
        return {"estimate": est}
    prompt = req.prompt
    if req.enhance:
        prompt = _call(script.enhance_prompt, req.prompt, target="image", content_language=req.content_language,
                       style=req.style, provider=req.text_provider)["prompt"]
    imgs, demo = _call(images.generate, prompt, provider=req.provider, aspect_ratio=req.aspect_ratio, n=req.n)
    assets = [storage.save_bytes(img, "png", source="demo" if demo else req.provider, prompt=prompt,
                                 meta={"aspect_ratio": req.aspect_ratio, "demo": demo}) for img in imgs]
    return {"prompt": prompt, "assets": assets, "demo": demo}


@router.get("/video-providers")
def list_video_providers():
    return {"providers": video_providers.catalog()}


@router.get("/tts/voices")
def list_voices():
    return {"voices": tts.VOICES, "default": tts.DEFAULT_VOICE}


@jobs.runner("video")
def run_video(ctx: jobs.JobContext, params: dict) -> dict:
    req = VideoRequest(**params["req"])

    def make(sctx: jobs.StepContext) -> dict:
        data, demo = video_providers.generate(req.provider, params["prompt"], aspect_ratio=req.aspect_ratio,
                                              duration=req.duration_seconds, resolution=req.resolution,
                                              on_progress=ctx.progress, on_submitted=sctx.set_external,
                                              task_id=sctx.external_id)
        asset = storage.save_bytes(data, "mp4", source="demo" if demo else req.provider, prompt=params["prompt"],
                                   meta={"aspect_ratio": req.aspect_ratio, "demo": demo})
        return {"asset_id": asset["id"], "demo": demo}

    out = ctx.step("video", make, kind="video", provider=req.provider)
    return {"asset": storage.get(out["asset_id"]), "demo": out["demo"], "cost": jobs.cost_summary(ctx.job_id)}


@router.post("/videos/generate")
def generate_video(req: VideoRequest):
    est = _gate(_enhance_item(req, "video") + [estimates.video("video", "Video", req.provider,
                                                               seconds=req.duration_seconds,
                                                               resolution=req.resolution)], req)
    if req.dry_run:
        return {"estimate": est}
    prompt = req.prompt
    if req.enhance:
        prompt = _call(script.enhance_prompt, req.prompt, target="video", content_language=req.content_language,
                       provider=req.text_provider)["prompt"]
    job = jobs.start("video", {"req": req.model_dump(), "prompt": prompt},
                     kind=video_providers.normalize(req.provider), title=req.prompt[:80],
                     **estimates.job_extra(est, req.approved_usd))
    return {"job": job, "prompt": prompt, "estimate": est}


@router.post("/plans")
def plan(req: PlanRequest):
    est = _gate([script.estimate_script(req.topic, provider=req.provider, fmt=req.format,
                                        target_seconds=req.target_seconds, content_language=req.content_language,
                                        style=req.style, max_scene_seconds=8)], req)
    if req.dry_run:
        return {"estimate": est}
    return _call(script.write_script, req.topic, provider=req.provider, fmt=req.format,
                 target_seconds=req.target_seconds, content_language=req.content_language, style=req.style,
                 max_scene_seconds=8)


@jobs.runner("scenes")
def run_scenes(ctx: jobs.JobContext, params: dict) -> dict:
    """Rejadagi har bir sahna uchun video klip yaratadi, so'ng (ixtiyoriy) avtomatik montaj qiladi."""
    req = GenerateScenesRequest(**params)
    aspect = "9:16" if req.format == "short" else "16:9"
    clips = []
    n = len(req.scenes)
    for i, scene in enumerate(req.scenes):
        def sub(p: float, msg: str, i=i):
            ctx.progress((i + p) / (n + 1), f"Sahna {i + 1}/{n}: {msg}")

        def make(sctx: jobs.StepContext, scene: Scene = scene, sub=sub) -> dict:
            data, demo = video_providers.generate(req.video_provider, scene.video_prompt, aspect_ratio=aspect,
                                                  duration=scene.duration_seconds, on_progress=sub,
                                                  on_submitted=sctx.set_external, task_id=sctx.external_id)
            asset = storage.save_bytes(data, "mp4", source="demo" if demo else req.video_provider,
                                       prompt=scene.video_prompt, meta={"scene": scene.index, "demo": demo})
            return {"asset_id": asset["id"]}

        out = ctx.step(f"scene:{i}:video", make, kind="video", provider=req.video_provider)
        clips.append({"asset_id": out["asset_id"], "transition": scene.transition,
                      "caption": scene.on_screen_text or scene.narration})
    result: dict = {"clips": clips}
    if req.auto_render and clips:
        ctx.progress(n / (n + 1), "Montaj qilinmoqda")
        result["montage"] = ctx.step("montage", lambda s: render_clips(
            clips=clips, fmt=req.format, audio_asset_id=req.music_asset_id, burn_subtitles=req.burn_subtitles,
            title="Avto montaj"), kind="montage")
    result["cost"] = jobs.cost_summary(ctx.job_id)
    return result


@router.post("/plans/generate")
def generate_scenes(req: GenerateScenesRequest):
    est = _gate([estimates.video(f"scene:{i}:video", f"{i + 1}-sahna: video", req.video_provider,
                                 seconds=sc.duration_seconds, resolution="720p") for i, sc in enumerate(req.scenes)], req)
    if req.dry_run:
        return {"estimate": est}
    job = jobs.start("scenes", req.model_dump(), title=f"{len(req.scenes)} ta sahna",
                     **estimates.job_extra(est, req.approved_usd))
    return {"job": job, "estimate": est}


@router.post("/metadata")
def metadata(req: MetadataRequest):
    est = _gate([script.estimate_metadata(req.summary, content_language=req.content_language,
                                          platform=req.platform, provider=req.provider)], req)
    if req.dry_run:
        return {"estimate": est}
    return _call(script.write_metadata, req.summary, content_language=req.content_language,
                 platform=req.platform, provider=req.provider)
