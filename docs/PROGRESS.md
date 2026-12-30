# v0.3 jarayoni

| Bosqich | Holat | Testlar | Izoh |
|---|---|---|---|
| 0. Tayyorgarlik | ✅ bajarildi | v0.2: 9/9 | v0.3 branch, modellar tekshirildi, imageio-ffmpeg filtrlari tasdiqlandi |
| 1. Paket tuzilmasi | ✅ bajarildi | 29/29 | `src/ai_content_studio`, pyproject, CLI, ma'lumotlar papkasi, ffprobe'siz FFmpeg, veb'ni FastAPI beradi |
| 2. Xavfsizlik (B) | — | — | |
| 3. Modellar (A) | — | — | |
| 4. SQLite (D) | — | — | |
| 5. Montaj (C) | — | — | |
| 6. Yangi imkoniyatlar | — | — | |
| 7. Veb | — | — | |
| 8. PyPI va CI | — | — | |
| 9. APK | — | — | |
| 10. Ochiq kod | — | — | |
| 11. Video material | — | — | |
| 12. Yakuniy | — | — | |

## 1-bosqich tafsilotlari (2026-12-31)

- Sinalgan (Linux konteyner): 29 ta test, barchasi imageio-ffmpeg 0.8.2 ichidagi ffmpeg 9.0.2 bilan (tizim ffmpeg ishlatilmagan).
- Sinalgan: `ai-content-studio --no-browser --port 8766` → `/`, `/studio/`, `/images/`, `/videos/`, `/montage/`,
  `/publish/`, `/library/`, `/settings/`, `/api/health`, `/docs` hammasi 200 (`ACS_WEB_DIR=web/out` bilan).
- `next build` (Next 16) muvaffaqiyatli, `tsc --noEmit` xatosiz.
- Veb backend manzili: sahifa backenddan ochilsa avtomatik `window.location.origin`.
- README hali v0.2 bo'yicha (10-bosqichda qayta yoziladi).

## Sinalmagan narsalar

- Haqiqiy kalitlar bilan hech bir provayder hali sinalmagan.
- imageio-ffmpeg'ning Windows binari hali tekshirilmagan.
- `ai-content-studio` buyrug'i Windows'da hali ishga tushirib ko'rilmagan.
- Brauzerni avtomatik ochish (`webbrowser.open`) konteynerda sinab bo'lmaydi.
