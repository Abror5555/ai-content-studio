"""Rasm, video va Claude reja/prompt endpointlari."""
from fastapi import APIRouter, HTTPException

from .. import jobs, storage
from ..schemas import EnhanceRequest, GenerateScenesRequest, ImageRequest, MetadataRequest, PlanRequest, VideoRequest
from ..services import claude, gemini, openai_images
from ..services.claude import ClaudeNotConfigured
from .montage import start_render

router = APIRouter(prefix="/api", tags=["create"])


def _claude_call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ClaudeNotConfigured as exc:
        raise HTTPException(400, str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"Claude xatosi: {exc}") from exc


@router.post("/prompts/enhance")
def enhance(req: EnhanceRequest):
    return _claude_call(claude.enhance_prompt, req.idea, target=req.target,
                        content_language=req.content_language, style=req.style)


@router.post("/images/generate")
def generate_image(req: ImageRequest):
    prompt = req.prompt
    if req.enhance:
        prompt = _claude_call(claude.enhance_prompt, req.prompt, target="image",
                              content_language=req.content_language, style=req.style)["prompt"]
    try:
        if req.provider == "openai":
            images = openai_images.generate(prompt, aspect_ratio=req.aspect_ratio, n=req.n)
        else:
            images = []
            for _ in range(req.n):
                images.extend(gemini.generate_image(prompt, aspect_ratio=req.aspect_ratio))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, str(exc)) from exc
    assets = [storage.save_bytes(img, "png", source=req.provider, prompt=prompt,
                                 meta={"aspect_ratio": req.aspect_ratio}) for img in images]
    return {"prompt": prompt, "assets": assets}


def _veo_job(prompt: str, aspect: str, duration: int, negative: str, meta: dict):
    def run(ctx: jobs.JobContext) -> dict:
        data = gemini.generate_video(prompt, aspect_ratio=aspect, duration_seconds=duration,
                                     negative_prompt=negative, on_progress=ctx.progress)
        return {"asset": storage.save_bytes(data, "mp4", source="veo", prompt=prompt, meta=meta)}
    return run


@router.post("/videos/generate")
def generate_video(req: VideoRequest):
    prompt = req.prompt
    if req.enhance:
        prompt = _claude_call(claude.enhance_prompt, req.prompt, target="video",
                              content_language=req.content_language)["prompt"]
    job = jobs.submit("veo", _veo_job(prompt, req.aspect_ratio, req.duration_seconds, req.negative_prompt,
                                      {"aspect_ratio": req.aspect_ratio}), title=req.prompt[:80])
    return {"job": job, "prompt": prompt}


@router.post("/plans")
def plan(req: PlanRequest):
    return _claude_call(claude.plan_video, req.topic, content_language=req.content_language,
                        target_seconds=req.target_seconds, fmt=req.format, style=req.style)


@router.post("/plans/generate")
def generate_scenes(req: GenerateScenesRequest):
    """Rejadagi har bir sahna uchun Veo klip yaratadi, so'ng (ixtiyoriy) avtomatik montaj qiladi."""
    aspect = "9:16" if req.format == "short" else "16:9"

    def run(ctx: jobs.JobContext) -> dict:
        clips = []
        n = len(req.scenes)
        for i, scene in enumerate(req.scenes):
            def sub(p: float, msg: str, i=i):
                ctx.progress((i + p) / (n + 1), f"Sahna {i + 1}/{n}: {msg}")
            data = gemini.generate_video(scene.video_prompt, aspect_ratio=aspect,
                                         duration_seconds=scene.duration_seconds, on_progress=sub)
            asset = storage.save_bytes(data, "mp4", source="veo", prompt=scene.video_prompt,
                                       meta={"scene": scene.index})
            clips.append({"asset_id": asset["id"], "transition": scene.transition,
                          "caption": scene.on_screen_text or scene.narration})
        result: dict = {"clips": clips}
        if req.auto_render and clips:
            ctx.progress(n / (n + 1), "Montaj qilinmoqda")
            result["montage"] = start_render(
                clips=clips, fmt=req.format, audio_asset_id=req.music_asset_id,
                burn_subtitles=req.burn_subtitles, title="Avto montaj", ctx=ctx, inline=True,
            )
        return result

    return {"job": jobs.submit("scenes", run, title=f"{len(req.scenes)} ta sahna")}


@router.post("/metadata")
def metadata(req: MetadataRequest):
    return _claude_call(claude.write_metadata, req.summary, content_language=req.content_language,
                        platform=req.platform)
