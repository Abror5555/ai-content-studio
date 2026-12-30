from fastapi import APIRouter, HTTPException

from .. import jobs, storage
from ..schemas import MontageRequest
from ..services import montage

router = APIRouter(prefix="/api", tags=["montage"])


def _audio_path(asset_id: str | None):
    if not asset_id:
        return None
    a = storage.get(asset_id)
    if not a or a["kind"] not in ("audio", "video"):
        raise HTTPException(400, f"Sahna ovozi topilmadi: {asset_id}")
    return storage.path_of(asset_id)


def _build_spec(clips: list[dict], fmt: str, audio_asset_id: str | None, audio_mode: str,
                audio_volume: float, burn_subtitles: bool) -> montage.MontageSpec:
    specs = []
    for c in clips:
        item = storage.get(c["asset_id"])
        if not item or item["kind"] not in ("image", "video"):
            raise HTTPException(400, f"Klip topilmadi yoki rasm/video emas: {c['asset_id']}")
        specs.append(montage.ClipSpec(path=storage.path_of(c["asset_id"]), kind=item["kind"],
                                      duration=c.get("duration"), transition=c.get("transition", "cut"),
                                      caption=c.get("caption", ""), audio=_audio_path(c.get("audio_asset_id"))))
    audio = None
    if audio_asset_id:
        a = storage.get(audio_asset_id)
        if not a or a["kind"] not in ("audio", "video"):
            raise HTTPException(400, "Audio fayl topilmadi")
        audio = storage.path_of(audio_asset_id)
    return montage.MontageSpec(clips=specs, fmt=fmt, audio_path=audio, audio_mode=audio_mode,
                               audio_volume=audio_volume, burn_subtitles=burn_subtitles)


def start_render(*, clips: list[dict], fmt: str, audio_asset_id: str | None = None, audio_mode: str = "music",
                 audio_volume: float = 0.35, burn_subtitles: bool = False, title: str = "",
                 ctx: jobs.JobContext | None = None, inline: bool = False) -> dict:
    spec = _build_spec(clips, fmt, audio_asset_id, audio_mode, audio_volume, burn_subtitles)

    def run(job_ctx: jobs.JobContext) -> dict:
        asset_id, out = storage.new_path("mp4")
        info = montage.render(spec, out, on_progress=job_ctx.progress)
        asset = storage.register(asset_id, out, source="montage", prompt=title, meta={**info, "format": fmt})
        return {"asset": asset}

    if inline and ctx is not None:
        return run(ctx)
    return jobs.submit("montage", run, title=title or f"Montaj ({len(clips)} klip)")


@router.post("/montage/render")
def render(req: MontageRequest):
    job = start_render(clips=[c.model_dump() for c in req.clips], fmt=req.format,
                       audio_asset_id=req.audio_asset_id, audio_mode=req.audio_mode,
                       audio_volume=req.audio_volume, burn_subtitles=req.burn_subtitles, title=req.title)
    return {"job": job}
