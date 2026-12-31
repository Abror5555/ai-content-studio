"""Wheel'ga tayyor veb-ilovani (web/out, Next.js statik eksport) `ai_content_studio/web` sifatida qo'shadi.

Foydalanuvchiga Node.js kerak emas: veb fayllar paket ichida keladi. web/out git'da yo'q, uni CI yig'adi
(`cd web && npm ci && npx next build`). sdist ham web/out ni o'z ichiga oladi, shuning uchun sdist'dan
yig'ilgan wheel'da ham veb bor. `ACS_REQUIRE_WEB=1` bo'lsa web/out siz yig'ish xato beradi (reliz uchun).
"""
from __future__ import annotations

import os
from pathlib import Path

from hatchling.builders.hooks.plugin.interface import BuildHookInterface


class CustomBuildHook(BuildHookInterface):
    def initialize(self, version: str, build_data: dict) -> None:
        if self.target_name != "wheel" or version == "editable":
            return
        out = Path(self.root) / "web" / "out"
        if (out / "index.html").is_file():
            build_data["force_include"][str(out)] = "ai_content_studio/web"
            return
        msg = "web/out topilmadi: avval `cd web && npm ci && npx next build` ni bajaring."
        if os.environ.get("ACS_REQUIRE_WEB") == "1":
            raise RuntimeError(msg)
        self.app.display_warning(msg + " Wheel veb fayllarsiz yig'ildi (faqat API).")
