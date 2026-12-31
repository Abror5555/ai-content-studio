# AI Content Studio v0.3 — ish rejasi

> Holat: **tasdiq kutilmoqda**. Ish `v0.3` branch'ida, `main` ga tegilmaydi.
> Har bosqich oxirida: testlar o'tadi → `CLAUDE.md` va `docs/PROGRESS.md` yangilanadi → commit.
> "Ishlaydi" faqat sinab ko'rilgan narsa uchun yoziladi; sinalmagani alohida "sinalmagan" deb belgilanadi.

## 0-bosqich. Tayyorgarlik (bajarildi)

- Repo klonlandi, `v0.3` branch yaratildi (hozircha faqat lokal, push qilinmagan).
- v0.2 testlari: **9/9 o'tdi** (Linux, Python 3.13, tizim ffmpeg 6.1).
- `imageio-ffmpeg 0.8.2` (ffmpeg 9.0.2, Linux): `xfade`, `zoompan`, `subtitles`/libass (harfbuzz, fribidi, fontconfig), `gradients`, `libx264`, `libmp3lame`, `aac` bor; `ffprobe` yo'q — tasdiqlandi. Windows binari 8-bosqichda tekshiriladi.
- PyPI'da `ai-content-studio` nomi band emas (`pip index versions` — topilmadi).
- Modellar rasmiy hujjatdan tekshirildi → `ARCHITECTURE.md` §5.

## 1-bosqich. Paket tuzilmasi va poydevor

Nima uchun birinchi: keyingi barcha tuzatishlar yangi yo'llarda bir marta yoziladi.

- `backend/app` → `src/ai_content_studio`, `backend/tests` → `tests`, `pyproject.toml` (hatchling, `[project.scripts] ai-content-studio = "ai_content_studio.cli:main"`).
- `paths.py`: ma'lumotlar foydalanuvchi papkasida (platformdirs), `--data-dir`, `--import-v02`.
- `services/ffmpeg_utils.py`: imageio-ffmpeg yo'li, ffprobe'siz davomiylik va audio aniqlash. Barcha `ffprobe`/`"ffmpeg"` chaqiriqlari shu modulga o'tadi.
- `cli.py`: port, brauzer, `proxy_headers=False`.
- FastAPI veb fayllarni beradi (`routers/web.py`), veb build hali qo'lda.
- **Testlar:** v0.2 ning 9 ta testi yangi tuzilmada; PATH'da ffmpeg/ffprobe bo'lmaganda ham o'tishi; `media_info` (davomiylik ±0,05 s, audio bor/yo'q); ma'lumotlar papkasi ishga tushirilgan papkada emasligi.

## 2-bosqich. Xavfsizlik (B)

- XSS: callback'da `html.escape` + CSP. Test: `error=<script>…` javobda ekranlangan.
- Host tekshiruvi. Test: `Host: evil.com` → 400; `127.0.0.1:8000`, `localhost` → 200; `ALLOWED_HOSTS` dagi domen → 200 (token bilan).
- Origin tekshiruvi. Test: `Origin: https://evil.com` bilan POST → 403; o'z manzili va `capacitor://localhost` → 200; Origin'siz (curl) → 200; `Sec-Fetch-Site: cross-site` → 403; multipart yuklash ham tekshiriladi.
- Loopback'dan boshqa manzilda tokensiz ishga tushmaslik. Test: `cli` `--host 0.0.0.0` tokensiz → chiqish kodi ≠ 0; `scope["server"]` loopback emas → 503.
- Kalit tahriri huquqi. Test: `X-Forwarded-For`/`CF-Connecting-IP` bor, Host = tunnel domeni → 403; token bilan → 200.
- `youtube_token.json` va `secrets.json` `write_private` orqali. Test: POSIX'da huquq `0o600`.

## 3-bosqich. Modellar (A)

- Boshlanishida har model sahifasi va narxlar qayta ochiladi (keshlangan nusxalar eskirgan bo'lishi mumkin). Natija `ARCHITECTURE.md` §5 jadvalida.
- `models.py` reestri, `GET/PUT /api/settings/models`, Sozlamalarda "Modellar" bo'limi.
- Provayderlar yangilanadi: `gpt-6.2-sol`, `gpt-image-2.6-flare|sunburst`, `gemini-3.8-flash`, `gemini-nano-banana-2.1`, `gemini-3.8-flash-tts` (Interactions, `speech_metadata`, WAV), `gemini-omni-1.1-flash` (Veo o'rniga, Interactions), `claude-opus-5-6`, Seedance 2.6 + 2.5 Flash.
- `ModelUnavailable`: sana o'tgan yoki provayder "model yo'q/yopilgan" desa — tushunarli o'zbekcha xabar (UI tilida).
- `.env.example` va README yangilanadi.
- **Testlar:** har provayder uchun so'rov tanasi (MockTransport); 404/`model_not_found` → `ModelUnavailable` va xabar matni; sana o'tgan model uchun tashqi so'rov yuborilmasligi; Sozlamalardan o'zgartirilgan model chaqiruvda ishlatilishi; koddagi boshqa joylarda model nomi yo'qligi (grep testi).

## 4-bosqich. SQLite va davom ettirish (D)

- `db.py`, `engine/jobs.py`, `engine/steps.py`; `assets.json` → `assets` jadvali (bir martalik migratsiya).
- Studiya "To'liq tayyorlash" har sahna amalini qadam qiladi; Seedance task id va Gemini interaction id qadamga yoziladi.
- **Testlar:** (1) vazifa 3-sahnada "uzilib" qoladi (istisno bilan simulyatsiya) → yangi app obyekti → davom ettirish → 1–2-sahna uchun pullik mock **qayta chaqirilmaydi**, 3-sahnadan davom etadi; (2) `submitted` qadam: yangi task yaratilmaydi, eski id so'raladi; (3) `assets.json` dan migratsiya; (4) ikki oqim bir vaqtda yozganda yo'qotish yo'q.

## 5-bosqich. Montaj (C)

- Avval o'lchov: 20 daqiqalik film (150 × 8 s, 1080p, rasm + ovoz) bitta buyruqda: vaqt, eng yuqori xotira (RSS). Natija PROGRESS.md da raqam bilan.
- Timeline asosidagi SRT; diktor ovozi o'tishda yutilmaydi.
- Kerak bo'lsa bo'laklab yig'ish (video `-c copy` concat, audio PCM), bo'laklar keshi.
- Shriftlar (Noto, OFL litsenziya fayli bilan), CJK uchun belgi bo'yicha bo'lish.
- **Testlar:** 20×8 s + 19 o'tish → film 150,5 s ±0,1, oxirgi subtitr ≤ film oxiri, har subtitr o'z sahnasi oralig'ida; `o'g'il, g'oz, Ўзбек, العربية, 中文字幕` matnli kadr: libass jurnalida yetishmayotgan glif yo'q + kadr rasmini ko'z bilan tekshirish; uzun film testi (qisqartirilgan) bo'laklab yig'ishda davomiylik aniqligi.

## 6-bosqich. Yangi imkoniyatlar

- Qahramon namunalari (yaratish, ko'rish, almashtirish, sahnada ishlatish).
- Rasmdan video (Seedance `first_frame`, Omni rasm kirishi). Seedance rasmni base64'da qabul qilmasa: BytePlus fayl yuklash yoki `PUBLIC_BASE_URL` — hujjatdan aniqlanadi.
- Narx taxmini, tasdiq oynasi, ish oxirida sarf.
- **Testlar:** sahna rasmi so'roviga qahramon namunasi qo'shilgani; video so'rovida `first_frame` va rasm borligi; tasdiqsiz pullik produce → 409; tayyor qadamlar narxga kirmasligi; demo rejimda narx $0.

## 7-bosqich. Veb interfeys

- Bir xil manba (backend manzili avtomatik), Modellar, narx oynasi, "Davom ettirish", qahramonlar, sarf xulosasi; uz/ru/en tarjimalar.
- Mavjud bo'limlar saqlanadi: Studiya, Rasmlar, Videolar, Montaj, Joylash, Kutubxona, Sozlamalar, sozlash ustasi, demo rejim.
- **Testlar:** `tsc --noEmit`, `next build`; paket o'rnatilgandan keyin har sahifa (`/`, `/studio/`, …) 200 qaytaradi; demo rejimda brauzerda mavzudan filmgacha qo'lda o'tib, skrinshot bilan tekshiriladi.

## 8-bosqich. PyPI paketi va CI

- Wheel ichida `web/` va `fonts/`; `pip install dist/*.whl` → `ai-content-studio` ishlaydi.
- `.github/workflows/tests.yml` (Ubuntu + Windows, 3.11–3.13), `publish.yml` (GitHub Release → Trusted Publishing; uzdublyaj'dagi `publish.yml` namuna), Windows "toza" smoke job.
- imageio-ffmpeg Windows binarida kerakli filtrlar borligi tekshiriladi.
- Siz qilasiz: pypi.org'da "pending trusted publisher" qo'shish (yo'riqnoma beraman).

## 9-bosqich. Android APK

- `android.yml`: `next build` → `cap sync` → `assembleRelease` → imzo (GitHub Secrets) → Release'ga APK.
- Siz qilasiz: `keytool` bilan keystore yaratib, 4 ta secret qo'shish (yo'riqnoma beraman). Keystore menda turmaydi.

## 10-bosqich. Ochiq kodga tayyorlash

- `LICENSE` (MIT), `README.md` (o'zbekcha) + `README.en.md`, `CHANGELOG.md`, `SECURITY.md`, `CONTRIBUTING` (qisqa).
- SVG chizmalar o'rniga haqiqiy skrinshotlar (demo rejim, kalitlarsiz).
- Kod va **butun git tarixi** (unshallow) bo'yicha kalit/shaxsiy ma'lumot qidiruvi (gitleaks + qo'lda). Commit muallif emaillari ham ko'rsatiladi. Topilsa — tarixni tozalash rejasi alohida ruxsat bilan.

## 11-bosqich. Video uchun material (docs/video/)

- `BRIEF.md` (faqat o'lchangan raqamlar), 6–8 ta 1920×1080 o'zbekcha skrinshot.
- 30–40 s multfilm: tayyor loyiha (ssenariy) va buyruqni men tayyorlayman; haqiqiy kalitlar bilan yaratishni **Siz kompyuteringizda** ishga tushirasiz (kalitlar chatga kelmaydi). Oldindan narx taxmini beraman.

## 12-bosqich. Yakuniy tekshiruv

- "Tayyor" shartlari bo'yicha jadval: sinalgan / CI'da sinalgan / sinalmagan.
- Haqiqiy kalitlar bilan sinov ro'yxati va taxminiy narx.

## Sizning ruxsatingiz kerak bo'ladigan joylar

| Amal | Qachon |
|---|---|
| `v0.3` branch'ini GitHub'ga push qilish (va undagi Actions ishga tushishi) | 1-bosqichdan boshlab, har bosqich oxirida |
| Pullik API so'rovi | faqat 11–12-bosqich, alohida so'rayman |
| `main` ga qo'shish, repo'ni ochiq qilish, PyPI'ga chiqarish, git tarixini qayta yozish | oxirida, alohida |

## Xavflar

- Gemini Omni va TTS 3.8 — yangi Interactions API; uzoq so'rovni `background` rejimda yuborib, keyin so'rash mumkinligi hujjatda aniq emas. Aniqlanmasa, Omni qadami qayta yoqilganda qayta yuboriladi (bu PROGRESS.md da ochiq yoziladi).
- Seedance birinchi kadr uchun ochiq URL talab qilishi mumkin.
- OpenAI TTS 2027-01-06 da yopiladi — v0.3 chiqishidan oldin bo'lishi mumkin.
- Narxlar o'zgarib turadi; taxmin "as of" sanasi bilan ko'rsatiladi.
- "Toza Windows" sharti CI'dagi Windows runner'da taxminan tekshiriladi; haqiqiy toza mashinada (Windows Sandbox) sinashni Sizga yo'riqnoma bilan qoldiraman.
- GitHub'da shunga o'xshash nomli boshqa loyiha bor (`naqashafzal/AI-Content-Studio`), PyPI nomi esa bo'sh.
