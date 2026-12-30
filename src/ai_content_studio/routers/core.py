from fastapi import APIRouter, File, HTTPException, UploadFile

from .. import jobs, storage
from ..config import get_settings
from ..languages import CONTENT_LANGUAGES
from ..services.montage import ffmpeg_available

router = APIRouter(prefix="/api", tags=["core"])

ALLOWED_UPLOAD = {"png", "jpg", "jpeg", "webp", "mp4", "mov", "webm", "mp3", "wav", "m4a", "ogg"}
MAX_UPLOAD = 500 * 1024 * 1024


@router.get("/health")
def health():
    return {"ok": True, "ffmpeg": ffmpeg_available()}


@router.get("/providers")
def providers():
    p = get_settings().providers()
    return {"providers": p, "ffmpeg": ffmpeg_available(),
            "demo": not any(p[k] for k in ("claude", "openai", "gemini"))}


@router.get("/languages")
def languages():
    return {"languages": [{"code": k, "name": v} for k, v in CONTENT_LANGUAGES.items()]}


@router.get("/assets")
def list_assets(kind: str | None = None):
    return {"assets": storage.list_assets(kind)}


@router.delete("/assets/{asset_id}")
def delete_asset(asset_id: str):
    if not storage.delete(asset_id):
        raise HTTPException(404, "Fayl topilmadi")
    return {"ok": True}


@router.post("/assets/upload")
async def upload_asset(file: UploadFile = File(...)):
    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    if ext not in ALLOWED_UPLOAD:
        raise HTTPException(400, f"Bu fayl turi qo'llab-quvvatlanmaydi: .{ext}")
    asset_id, path = storage.new_path(ext)
    size = 0
    with path.open("wb") as fh:
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)
            if size > MAX_UPLOAD:
                fh.close()
                path.unlink(missing_ok=True)
                raise HTTPException(413, "Fayl juda katta (maksimum 500 MB)")
            fh.write(chunk)
    return storage.register(asset_id, path, source="upload", prompt=file.filename or "")


@router.get("/jobs")
def list_jobs():
    return {"jobs": jobs.list_jobs()}


@router.get("/jobs/{job_id}")
def get_job(job_id: str):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Vazifa topilmadi")
    return job


@router.get("/jobs/{job_id}/steps")
def get_job_steps(job_id: str):
    if not jobs.get(job_id):
        raise HTTPException(404, "Vazifa topilmadi")
    return {"steps": jobs.steps(job_id)}


@router.post("/jobs/{job_id}/resume")
def resume_job(job_id: str):
    """To'xtagan yoki xato bilan tugagan vazifani o'sha joyidan davom ettiradi (tayyor qadamlar qayta to'lanmaydi)."""
    try:
        return jobs.resume(job_id)
    except KeyError as exc:
        raise HTTPException(404, "Vazifa topilmadi") from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
