"""Tayyor veb-ilovani (Next.js statik eksport) FastAPI'ning o'zi beradi.

Fayllar paket ichida: `ai_content_studio/web/` (wheel yig'ilganda `web/out` dan nusxalanadi).
Ishlab chiqishda boshqa papkani `ACS_WEB_DIR` bilan ko'rsatish mumkin.
Foydalanuvchiga Node.js kerak emas.
"""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

PACKAGE_WEB = Path(__file__).resolve().parent.parent / "web"
# `pip install -e .` (ishlab chiqish): wheel yig'ilmaydi, repo'dagi web/out ishlatiladi
REPO_WEB = Path(__file__).resolve().parents[3] / "web" / "out"


def web_dir() -> Path | None:
    for candidate in (os.environ.get("ACS_WEB_DIR", "").strip(), str(PACKAGE_WEB), str(REPO_WEB)):
        if candidate and (Path(candidate) / "index.html").is_file():
            return Path(candidate)
    return None


def mount(app: FastAPI) -> None:
    directory = web_dir()
    if directory is None:
        @app.get("/", include_in_schema=False)
        def root():
            return JSONResponse({"name": "AI Content Studio API", "docs": "/docs",
                                 "web": "Veb fayllar topilmadi (ishlab chiqish rejimi): web/ da `npm run build`, "
                                        "keyin ACS_WEB_DIR=web/out bilan ishga tushiring."})
        return
    app.mount("/", StaticFiles(directory=directory, html=True), name="web")
