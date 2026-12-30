# v0.3 jarayoni

| Bosqich | Holat | Testlar | Izoh |
|---|---|---|---|
| 0. Tayyorgarlik | ✅ bajarildi | v0.2: 9/9 | v0.3 branch, modellar tekshirildi, imageio-ffmpeg filtrlari tasdiqlandi |
| 1. Paket tuzilmasi | ✅ bajarildi | 29/29 | `src/ai_content_studio`, pyproject, CLI, ma'lumotlar papkasi, ffprobe'siz FFmpeg, veb'ni FastAPI beradi |
| 2. Xavfsizlik (B) | ✅ bajarildi | 67/67 (38 tasi xavfsizlik) | XSS, Host, Origin, tarmoqda token majburiy, kalit tahriri, 600 huquq |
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

## 2-bosqich tafsilotlari (2026-12-31)

- `security.py`: bitta ASGI middleware (Host → tarmoq/token majburiyligi → Origin → token). `hmac.compare_digest`.
- Haqiqiy uvicorn bilan sinalgan (konteyner, LAN IP 192.0.2.2):
  - tokensiz `uvicorn --host 0.0.0.0` → LAN orqali so'rov 503, 127.0.0.1 orqali 200;
  - `ai-content-studio --host 0.0.0.0` token bilan: tokensiz 401, token bilan 200, `Host: evil.com` 400,
    begona `Origin` bilan POST 403, o'z Origin'i bilan 200.
- Kalit tahriri: `X-Forwarded-For`, `CF-Connecting-IP`, `Forwarded`, `X-Real-IP`, `True-Client-IP` bilan 403.
- `secrets.json`, `youtube_token.json` (yangilanganda ham) `paths.write_private` orqali, POSIX'da 0600.
  Windows'da chmod faqat "read-only" bitini boshqaradi: himoyani `%LOCALAPPDATA%` beradi (SECURITY.md ga yoziladi).
- Token o'rnatilganda 127.0.0.1 dan ham token so'raladi (v0.2 dagi kabi). 7-bosqichda: CLI brauzerni
  `#token=...` bilan ochadi va veb uni o'zi saqlaydi (fragment serverga yuborilmaydi).

## Sinalmagan narsalar

- Haqiqiy kalitlar bilan hech bir provayder hali sinalmagan.
- imageio-ffmpeg'ning Windows binari hali tekshirilmagan.
- `ai-content-studio` buyrug'i Windows'da hali ishga tushirib ko'rilmagan.
- Brauzerni avtomatik ochish (`webbrowser.open`) konteynerda sinab bo'lmaydi.
