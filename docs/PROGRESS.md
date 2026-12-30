# v0.3 jarayoni

| Bosqich | Holat | Testlar | Izoh |
|---|---|---|---|
| 0. Tayyorgarlik | ✅ bajarildi | v0.2: 9/9 | v0.3 branch, modellar tekshirildi, imageio-ffmpeg filtrlari tasdiqlandi |
| 1. Paket tuzilmasi | ✅ bajarildi | 29/29 | `src/ai_content_studio`, pyproject, CLI, ma'lumotlar papkasi, ffprobe'siz FFmpeg, veb'ni FastAPI beradi |
| 2. Xavfsizlik (B) | ✅ bajarildi | 67/67 (38 tasi xavfsizlik) | XSS, Host, Origin, tarmoqda token majburiy, kalit tahriri, 600 huquq |
| 3. Modellar (A) | ✅ bajarildi | 91/91 (24 tasi modellar) | `models.py` reestri, Sozlamalar API, yangi API'lar (Interactions), yopilgan model xabari |
| 4. SQLite (D) | ✅ bajarildi | 99/99 (8 tasi davom ettirish) | `studio.db`: jobs, steps, assets, cost_ledger; avtomatik davom ettirish |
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

## 3-bosqich tafsilotlari (2026-12-31)

- Qayta tekshiruvda topildi: `gemini-omni-1.1-flash` 2026-12-10 da yopilgan → `gemini-omni-1.2-flash`;
  `gemini-2.5-flash` 2026-12-01 dan yo'naltiriladi → `gemini-3.8-flash`; `gpt-image-2.6` degan ID yo'q (flare/sunburst).
- Model nomlari faqat `models.py` da (grep testi). `.env` dagi yopilgan model (masalan v0.2 dagi `OPENAI_TEXT_MODEL=gpt-5`)
  e'tiborsiz qoladi va Sozlamalarda ogohlantirish chiqadi.
- `GET/PUT /api/settings/models` (o'zgartirish faqat token yoki to'liq lokal so'rov bilan).
- Yopilgan model: sana o'tgan bo'lsa so'rov yuborilmaydi; provayder 404/`model_not_found`/"deprecated" qaytarsa — `409` va
  `{"code": "model_unavailable", "message": "«…» modeli … yopilgan. Sozlamalar → Modellar bo'limida «…» ni tanlang."}`.
- Har provayder so'rovi mock bilan tekshirilgan (OpenAI matn/rasm/edits, Gemini matn/rasm, Gemini TTS Interactions,
  Gemini Omni, Seedance first_frame, Claude). **Haqiqiy kalit bilan hech biri sinalmagan.**
- Sarf yig'ish (`services/usage.py`): provayderlar token/soniya/rasm sonini yozadi (6-bosqichda narx hisobiga ulanadi).

## 4-bosqich tafsilotlari (2026-12-31)

- Test (mock Seedance): 3-sahnada "server o'chdi" → qayta yoqildi → hech bir sahna uchun ikkinchi Seedance vazifasi
  yaratilmadi, 3-sahna eski task id bilan kutildi, sarf jadvalida har sahna bir marta.
- Jonli sinov (haqiqiy jarayon, demo rejim): produce paytida `kill -9` → qayta yoqish → vazifa davom etdi; 12 sahna qadamidan
  faqat o'chirish paytida bajarilayotgan 1 tasi qayta bajarildi, qolganlari `attempt=1`. Ikkinchi marta o'chirib yoqilganda
  ham to'g'ri tugadi.
- `assets.json` → `assets` jadvali (bir martalik, `assets.json.migrated` qoladi). Loyihalar JSON'da qoldi.
- Cheklov: sinxron so'rovlar (Omni, rasm, ovoz) aynan o'chish paytida bo'lsa, o'sha bitta qadam qayta yuboriladi.

## Sinalmagan narsalar

- Haqiqiy kalitlar bilan hech bir provayder hali sinalmagan (so'rov formatlari hujjat va mock bo'yicha).
- Gemini Omni uzun so'rovni `background` rejimda yuborish (qayta yoqilganda davom ettirish uchun) hujjatda aniq emas; hozir sinxron.
- imageio-ffmpeg'ning Windows binari hali tekshirilmagan.
- `ai-content-studio` buyrug'i Windows'da hali ishga tushirib ko'rilmagan.
- Brauzerni avtomatik ochish (`webbrowser.open`) konteynerda sinab bo'lmaydi.
