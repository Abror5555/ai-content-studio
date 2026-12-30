"""AI Content Studio backend.

Ishga tushirish:  ai-content-studio            (yoki: python -m ai_content_studio)
Ishlab chiqish:   uvicorn ai_content_studio.main:app --reload --port 8000
API hujjatlari:   http://127.0.0.1:8000/docs
"""
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import __version__, storage
from .config import get_settings
from .routers import core, create, montage, publish, setup, studio, web

settings = get_settings()

app = FastAPI(title="AI Content Studio", version=__version__,
              description="Rasm, video, montaj va YouTube/Instagram'ga yuklash uchun API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

OPEN_PATHS = ("/api/health", "/api/youtube/callback", "/media/", "/docs", "/openapi.json")


@app.middleware("http")
async def access_token(request: Request, call_next):
    token = get_settings().app_access_token
    path = request.url.path
    if token and request.method != "OPTIONS" and path.startswith("/api") and not path.startswith(OPEN_PATHS):
        if request.headers.get("x-app-token") != token:
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "Kirish kaliti noto'g'ri"}, status_code=401)
    return await call_next(request)


app.include_router(core.router)
app.include_router(create.router)
app.include_router(montage.router)
app.include_router(publish.router)
app.include_router(setup.router)
app.include_router(studio.router)
app.mount("/media", StaticFiles(directory=storage.media_dir()), name="media")
web.mount(app)  # eng oxirida: "/" dagi veb-ilova (paket ichidagi tayyor fayllar)


__all__ = ["app", "HTTPException"]
