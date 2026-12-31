"""AI Content Studio backend.

Ishga tushirish:  ai-content-studio            (yoki: python -m ai_content_studio)
Ishlab chiqish:   uvicorn ai_content_studio.main:app --reload --port 8000
API hujjatlari:   http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import __version__, models, storage
from .config import get_settings
from .routers import core, create, montage, publish, settings as settings_router, setup, studio, web
from .security import SecurityMiddleware

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Server qayta yoqilganda to'xtab qolgan vazifalar o'sha joyidan davom etadi (AUTO_RESUME=false — faqat tugma bilan)
    from . import jobs
    jobs.recover(auto_resume=get_settings().auto_resume)
    yield


app = FastAPI(title="AI Content Studio", version=__version__, lifespan=lifespan,
              description="Rasm, video, montaj va YouTube/Instagram'ga yuklash uchun API")


@app.exception_handler(models.ModelUnavailable)
async def _model_unavailable(request: Request, exc: models.ModelUnavailable):
    """Yopilgan model: qayerda aniqlansa ham (narx taxmini, so'rov) — 409 va tushunarli xabar."""
    return JSONResponse(status_code=409, content={"detail": exc.as_dict()})

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Oxirgi qo'shilgan middleware birinchi ishlaydi: Host/Origin/Token tekshiruvi CORS'dan oldin.
app.add_middleware(SecurityMiddleware)


app.include_router(core.router)
app.include_router(create.router)
app.include_router(montage.router)
app.include_router(publish.router)
app.include_router(setup.router)
app.include_router(settings_router.router)
app.include_router(studio.router)
app.mount("/media", StaticFiles(directory=storage.media_dir()), name="media")
web.mount(app)  # eng oxirida: "/" dagi veb-ilova (paket ichidagi tayyor fayllar)


__all__ = ["app", "HTTPException"]
