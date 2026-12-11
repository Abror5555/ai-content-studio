from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse

from .. import jobs, storage
from ..schemas import InstagramPublishRequest, YouTubeUploadRequest
from ..services import instagram, youtube

router = APIRouter(prefix="/api", tags=["publish"])


@router.get("/youtube/status")
def yt_status():
    return youtube.status()


@router.get("/youtube/auth-url")
def yt_auth_url():
    try:
        return {"url": youtube.auth_url()}
    except RuntimeError as exc:
        raise HTTPException(400, str(exc)) from exc


@router.get("/youtube/callback", response_class=HTMLResponse)
def yt_callback(state: str = "", code: str = "", error: str = ""):
    if error:
        return HTMLResponse(f"<h3>YouTube ulanmadi: {error}</h3>", status_code=400)
    try:
        youtube.handle_callback(state, code)
    except Exception as exc:  # noqa: BLE001
        return HTMLResponse(f"<h3>Xato: {exc}</h3>", status_code=400)
    return HTMLResponse("<h3>YouTube ulandi. Bu oynani yopib, ilovaga qayting.</h3>"
                        "<script>setTimeout(()=>window.close(),1500)</script>")


@router.post("/youtube/disconnect")
def yt_disconnect():
    youtube.disconnect()
    return {"ok": True}


@router.post("/youtube/upload")
def yt_upload(req: YouTubeUploadRequest):
    item = storage.get(req.asset_id)
    if not item or item["kind"] != "video":
        raise HTTPException(400, "Video fayl topilmadi")
    path = storage.path_of(req.asset_id)

    def run(ctx: jobs.JobContext) -> dict:
        return youtube.upload(path, title=req.title, description=req.description, tags=req.tags,
                              privacy=req.privacy, shorts=req.shorts, language=req.content_language,
                              made_for_kids=req.made_for_kids, on_progress=ctx.progress)

    return {"job": jobs.submit("youtube", run, title=req.title)}


@router.get("/instagram/status")
def ig_status():
    try:
        return instagram.status()
    except Exception as exc:  # noqa: BLE001
        return {"configured": True, "warning": str(exc)[:300]}


@router.post("/instagram/publish")
def ig_publish(req: InstagramPublishRequest):
    item = storage.get(req.asset_id)
    if not item or item["kind"] not in ("image", "video"):
        raise HTTPException(400, "Rasm yoki video topilmadi")
    if item["kind"] == "image" and not item["filename"].endswith((".jpg", ".jpeg")):
        # Instagram faqat JPEG rasm qabul qiladi
        from ..services.montage import _run
        asset_id, jpg = storage.new_path("jpg")
        _run(["ffmpeg", "-y", "-i", str(storage.path_of(req.asset_id)), "-q:v", "2", str(jpg)])
        item = storage.register(asset_id, jpg, source="convert", prompt=item["prompt"])

    def run(ctx: jobs.JobContext) -> dict:
        return instagram.publish(item["filename"], kind=item["kind"], caption=req.caption, on_progress=ctx.progress)

    return {"job": jobs.submit("instagram", run, title=req.caption[:60])}
