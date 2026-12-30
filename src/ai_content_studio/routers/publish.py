import html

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


_CLOSE_SCRIPT = "setTimeout(()=>window.close(),1500)"
# Sahifada faqat shu bitta skript ishlashi mumkin (CSP hash), boshqa hech narsa yuklanmaydi.
_CSP = "default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{h}'; base-uri 'none'; form-action 'none'"


def _callback_page(message: str, status: int, close: bool = False) -> HTMLResponse:
    import base64
    import hashlib

    digest = base64.b64encode(hashlib.sha256(_CLOSE_SCRIPT.encode()).digest()).decode()
    body = f"<!doctype html><meta charset=utf-8><title>YouTube</title><h3>{html.escape(message)}</h3>"
    if close:
        body += f"<script>{_CLOSE_SCRIPT}</script>"
    return HTMLResponse(body, status_code=status, headers={
        "Content-Security-Policy": _CSP.format(h=digest),
        "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store",
    })


@router.get("/youtube/callback", response_class=HTMLResponse)
def yt_callback(state: str = "", code: str = "", error: str = ""):
    # error va xato matni foydalanuvchidan/tashqaridan keladi: HTML'ga faqat ekranlangan holda chiqadi
    if error:
        return _callback_page(f"YouTube ulanmadi: {error[:300]}", 400)
    try:
        youtube.handle_callback(state, code)
    except Exception as exc:  # noqa: BLE001
        return _callback_page(f"Xato: {str(exc)[:300]}", 400)
    return _callback_page("YouTube ulandi. Bu oynani yopib, ilovaga qayting.", 200, close=True)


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
        from ..services import ffmpeg_utils
        asset_id, jpg = storage.new_path("jpg")
        ffmpeg_utils.run(["-i", str(storage.path_of(req.asset_id)), "-q:v", "2", str(jpg)])
        item = storage.register(asset_id, jpg, source="convert", prompt=item["prompt"])

    def run(ctx: jobs.JobContext) -> dict:
        return instagram.publish(item["filename"], kind=item["kind"], caption=req.caption, on_progress=ctx.progress)

    return {"job": jobs.submit("instagram", run, title=req.caption[:60])}
