# AI Content Studio v0.3 — arxitektura

> Holat: **loyiha (tasdiq kutilmoqda)**. Bu hujjat v0.3 ning maqsadli tuzilishini tasvirlaydi.
> v0.2 dan farqlar har bo'limda "v0.2 da" deb belgilangan.
> Oxirgi yangilanish: 2026-12-31.

## 1. Umumiy ko'rinish

```
 Foydalanuvchi kompyuteri (Windows / Linux / macOS)
 ┌──────────────────────────────────────────────────────────────────────┐
 │  $ ai-content-studio            (pip install ai-content-studio)      │
 │      │                                                               │
 │      ▼  cli.py: ma'lumotlar papkasi, port, xavfsizlik tekshiruvi,     │
 │         uvicorn (127.0.0.1:8000), brauzerni ochish                   │
 │  ┌────────────────────────────────────────────────────────────────┐  │
 │  │ FastAPI (bitta jarayon)                                        │  │
 │  │  /            → paket ichidagi tayyor veb (web/out nusxasi)    │  │
 │  │  /api/*       → routers (studio, create, montage, publish, …)  │  │
 │  │  /media/*     → foydalanuvchi fayllari                         │  │
 │  │  middleware: Host → Origin → Token → (kalit tahriri huquqi)    │  │
 │  │                                                                │  │
 │  │  engine/  vazifa + qadam dvigateli (SQLite, davom ettirish)    │  │
 │  │  providers/ Claude, OpenAI, Gemini, Seedance (model reestri)   │  │
 │  │  media/   FFmpeg (imageio-ffmpeg), montaj, subtitr, shriftlar  │  │
 │  └────────────────────────────────────────────────────────────────┘  │
 │  Ma'lumotlar papkasi (platformdirs):                                 │
 │   %LOCALAPPDATA%\ai-content-studio\  studio.db, secrets.json,        │
 │   settings.json, assets\, projects\, youtube_token.json              │
 └──────────────────────────────────────────────────────────────────────┘
        ▲ HTTP (tarmoqda faqat APP_ACCESS_TOKEN bilan)
 ┌──────┴───────────┐
 │ Android (APK)    │  Capacitor, o'sha veb-kod; backend manzili va token
 └──────────────────┘  Sozlamalarda kiritiladi
```

Asosiy tamoyillar:

1. **Bitta buyruq, bitta jarayon.** Node.js faqat ishlab chiquvchiga kerak (veb yig'ish). Foydalanuvchi paketida tayyor statik fayllar bor, FastAPI ularni o'zi beradi.
2. **Kalitlar faqat backendda.** Brauzerga hech qachon qaytmaydi (v0.2 dagi qoida saqlanadi).
3. **Pullik qadam bir marta to'lanadi.** Har pullik amal SQLite'da qadam sifatida yoziladi; tayyor qadam qayta bajarilmaydi, tashqi xizmatga yuborilgan vazifa (Seedance task id, Gemini interaction id) saqlanadi va qayta yoqilganda o'shandan davom etadi.
4. **Model nomlari bitta joyda.** `models.py` reestri + Sozlamalardagi o'zgartirish. Koddagi boshqa joylarda model nomi yozilmaydi.
5. **Demo rejim hamma joyda ishlaydi**, kalitsiz va pulsiz.

## 2. Papkalar (maqsad)

```
ai-content-studio/
├── pyproject.toml                 hatchling; paket: ai-content-studio, buyruq: ai-content-studio
├── src/ai_content_studio/
│   ├── __init__.py, __main__.py   versiya, `python -m ai_content_studio`
│   ├── cli.py                     argumentlar, port, brauzer, xavfsizlik tekshiruvi
│   ├── paths.py                   ma'lumotlar papkasi (platformdirs), v0.2 dan import
│   ├── config.py                  .env + secrets.json + settings.json (v0.2 dagi mantiq)
│   ├── models.py                  MODEL REESTRI: rol → model, holat, yopilish sanasi, narx
│   ├── security.py                Host/Origin/Token middleware, kalit tahriri huquqi, private fayl yozish
│   ├── db.py                      SQLite (WAL), sxema, migratsiyalar
│   ├── jobs.py                    vazifa + qadam dvigateli (SQLite, davom ettirish)
│   ├── costs.py                   narx hisobi (reestr narxlari bo'yicha)
│   ├── storage.py, projects.py    fayllar va loyihalar (indeks SQLite'da)
│   ├── routers/                   core, setup, settings, studio, create, montage, publish, web (statik)
│   ├── services/
│   │   ├── llm.py                 Claude / OpenAI / Gemini matn
│   │   ├── images.py              Gemini / OpenAI rasm (+ qahramon namunalari)
│   │   ├── tts.py                 Gemini TTS (asosiy), OpenAI TTS (yopilguncha)
│   │   ├── video_providers.py     Gemini Omni, Seedance (rasmdan video)
│   │   ├── ffmpeg_utils.py        imageio-ffmpeg yo'li, davomiylik/audio aniqlash (ffprobe'siz)
│   │   ├── montage.py             normallash, o'tishlar, bo'laklab yig'ish, subtitr
│   │   ├── script.py, demo.py, youtube.py, instagram.py
│   ├── fonts/                     Noto shriftlari (lotin, kirill, arab, xitoy) + litsenziya
│   └── web/                       veb tayyor fayllari (CI'da web/out dan nusxalanadi, git'da yo'q)
├── tests/                         pytest (A–D har biri uchun alohida fayl)
├── web/                           Next.js manba kodi + android/ (Capacitor)
├── .github/workflows/             tests.yml, publish.yml (PyPI), android.yml (imzolangan APK)
└── docs/                          ARCHITECTURE, PLAN, PROGRESS, video/
```

v0.2 da: `backend/app/...`, ma'lumotlar `./storage` (ishga tushirilgan papkada), web alohida `npm run dev` bilan.

## 3. Ishga tushirish (cli.py)

```
ai-content-studio [--host 127.0.0.1] [--port 8000] [--data-dir PATH] [--no-browser]
                  [--import-v02 PATH_TO_OLD_STORAGE]
```

1. Ma'lumotlar papkasini aniqlaydi: `--data-dir` → `ACS_DATA_DIR` → `platformdirs.user_data_dir("ai-content-studio")`.
2. Agar `--host` loopback emas (`127.0.0.1`, `::1`, `localhost` dan boshqa) va `APP_ACCESS_TOKEN` bo'sh bo'lsa — **ishga tushmaydi**, tushunarli xabar chiqaradi.
3. Port band bo'lsa: xabar va keyingi bo'sh portni taklif qiladi (YouTube redirect URI portga bog'liqligi aytiladi).
4. `uvicorn.run(app, host, port, proxy_headers=False)` — uvicorn'ning `X-Forwarded-For` ni avtomatik ishonishi o'chiriladi.
5. Server tayyor bo'lgach `webbrowser.open("http://127.0.0.1:PORT/")`.

## 4. Xavfsizlik modeli (B bandi)

Middleware tartibi (har so'rovda):

| # | Tekshiruv | Qoida |
|---|---|---|
| 1 | **Host** | Ruxsat: `127.0.0.1`, `localhost`, `[::1]` (+port) va `ALLOWED_HOSTS` (masalan LAN IP yoki tunnel domeni). Boshqa Host → 400. DNS rebinding'ni yopadi. |
| 2 | **Bind manzil** | So'rov kelgan server soketi (`scope["server"]`) loopback emas va token yo'q → 503 (CLI'ni chetlab `uvicorn --host 0.0.0.0` qilinganda ham). `ALLOWED_HOSTS` ga loopback'dan boshqa manzil yozilsa ham token majburiy. |
| 3 | **Origin** | POST/PUT/PATCH/DELETE: `Origin` bo'lsa, u o'z manzilimiz, `CORS_ORIGINS` yoki Capacitor manzili bo'lishi shart, aks holda 403. `Origin` yo'q, lekin `Sec-Fetch-Site: cross-site` → 403. Brauzer bo'lmagan mijozlar (curl, testlar) Origin'siz ishlaydi. |
| 4 | **Token** | `APP_ACCESS_TOKEN` o'rnatilgan bo'lsa, `/api/*` uchun `x-app-token` majburiy (v0.2 dagi kabi). Taqqoslash `hmac.compare_digest`. |
| 5 | **Kalit tahriri** | `POST /api/setup/keys`, `PUT /api/settings/models`: token bo'lsa — token yetarli. Token yo'q bo'lsa — faqat: mijoz IP loopback **va** server soketi loopback **va** Host loopback **va** proksi sarlavhalari yo'q (`X-Forwarded-For`, `Forwarded`, `X-Real-IP`, `CF-Connecting-IP`, `True-Client-IP`, `X-Forwarded-Host`). Tunnel ortidagi so'rov "lokal" bo'lib ko'rinmaydi. |

Boshqa o'zgarishlar:

- `/api/youtube/callback`: `error` va xato matni `html.escape` qilinadi, sahifaga `Content-Security-Policy: default-src 'none'; script-src 'sha256-…'` qo'yiladi.
- `security.write_private(path, text)`: vaqtinchalik fayl → `chmod 600` → `replace`. `secrets.json` va `youtube_token.json` (va token yangilanganda ham) shu orqali yoziladi. Windows'da `chmod` faqat "read-only" bitini boshqaradi, himoyani foydalanuvchi papkasi (`%LOCALAPPDATA%`) beradi — README'da ochiq yoziladi.
- `/media/*` token talab qilmaydi (Instagram fayllarni o'zi yuklab oladi, `<img>` sarlavha yubora olmaydi); fayl nomlari 48 bitli tasodifiy id. Bu cheklov SECURITY.md da yoziladi.

## 5. Model reestri (A bandi)

`models.py` — yagona manba. Har yozuv:

```python
ModelSpec(id="gemini-3.8-flash-tts", role="tts", provider="gemini", api="interactions",
          status="active", shutdown=None, replacement=None,
          price={"unit": "...", "usd": ..., "as_of": "2026-12-31", "source": "<url>"},
          checked="2026-12-31")
```

- Rollar: `text.claude`, `text.openai`, `text.gemini`, `image.gemini`, `image.openai`, `tts.gemini`, `tts.openai`, `video.omni`, `video.seedance`, `video.seedance_flash`.
- Ustunlik: Sozlamalar (`settings.json`, UI "Modellar" bo'limi) → `.env` → reestrdagi standart.
- Chaqiruvdan oldin: sana `shutdown` dan o'tgan bo'lsa, so'rov yuborilmaydi va "Model X 2026-12-11 da yopilgan. Sozlamalar → Modellar bo'limida Y ni tanlang" xabari chiqadi.
- Chaqiruvdan keyin: provayder 404 / `model_not_found` / "deprecated" / "not supported" qaytarsa — xuddi shunday tushunarli xabarga aylantiriladi (`ModelUnavailable` xatosi).

### Rasmiy hujjatdan tekshirilgan modellar (3-bosqichda qayta tekshirildi, 2026-12-31)

| Rol | v0.2 | Holati | v0.3 standarti | API o'zgarishi |
|---|---|---|---|---|
| OpenAI matn | `gpt-5` | 2026-12-11 yopilgan | `gpt-6.2-sol` ($2 / $10 MTok) | Chat Completions + Structured Outputs; `developer` roli; `reasoning_effort` |
| OpenAI rasm | `gpt-image-1` | 2026-10-23 yopilgan | `gpt-image-2.6-flare` (yoki `-sunburst`) | **"gpt-image-2.6" ID yo'q.** O'lcham `WIDTHxHEIGHT` (16 ga karrali): 1536x864, 864x1536, 1024x1024. Namuna rasmlar → `/v1/images/edits` (`image[]`) |
| OpenAI ovoz | `gpt-4o-mini-tts` | 2027-01-06 da yopiladi | o'zgarmadi, ogohlantirish bilan; sanadan keyin so'rov yuborilmaydi | O'rinbosar `gpt-realtime-2.1-mini` `/v1/audio/speech` da ishlamaydi → asosiy ovoz Gemini |
| Gemini matn | `gemini-2.5-flash` | **2026-12-01 dan boshqa modelga yo'naltiriladi** | `gemini-3.8-flash` | `generateContent` saqlandi |
| Gemini rasm | `gemini-2.5-flash-image` | 2027-03-15 da yopiladi | `gemini-nano-banana-2.1` ($0.0336 / 1K rasm) | 14 tagacha namuna rasm (`inlineData`) |
| Gemini ovoz | `gemini-2.5-flash-preview-tts` | 2026-11-17 yopilgan | `gemini-3.8-flash-tts` | **Interactions API**, uslub `speech_metadata.style`, javob WAV. O'zbek tili bor |
| Google video | `veo-3.0-fast-generate-001` | 2026-06-30 yopilgan (Veo 3.1 preview'lar ham) | **`gemini-omni-1.2-flash`** (360p $0.0232, 720p $0.0695, 1080p $0.1043, 4k $0.2085 / s) | Interactions API, `response_format.duration` "3s"–"15s", 16:9 / 9:16, ovozni o'zi yaratadi, rasm `input` da |
| — | (nomzod `gemini-omni-1.1-flash`) | **2026-12-10 yopilgan** → 1.2 ga yo'naltiriladi | — | Sizning ro'yxatingizdagi nomzod ham eskirgan |
| Claude | `claude-opus-5-5` | ishlaydi | `claude-opus-5-6` ($4 / $20) | `output_config.format` (GA). Server-side fallback beta faqat hujjatda sanalgan modellarda (5.5 bor, 5.6 yo'q) |
| Seedance Flash | `…-2-5-flash-261115` | ishlaydi | `dreamina-seedance-2-6-flash-261215` (≈ $0.10/s, 720p) | birinchi kadr: `role: first_frame`, `ratio: adaptive`, base64 data URL qabul qilinadi |
| Seedance | `…-2-5-260628` | ishlaydi | `dreamina-seedance-2-6-261215` (≈ $0.25/s, 720p) | 2.6 da 480p yo'q (720p / 1080p / 4k) |

Manbalar va sanalar `models.py` dagi `SOURCES` / `CHECKED` da. Ayrim rasmiy sahifalarning faqat keshlangan
nusxasi ochildi (2026-11); 2026-12 dagi o'zgarishlar (Omni 1.1 → 1.2, 2.5 Flash yo'naltirilishi) bir nechta
mustaqil manba orqali tasdiqlandi. Narxlar taxmin uchun; haqiqiy summa provayder kabinetida.

**Narx qoidasi (2026-12-31).** Narx faqat reestrda aniq yozilgan sifat / o'lcham uchun hisoblanadi
(`costs._rate`). Jadvalda yo'q sifat uchun boshqa sifat narxi olinmaydi: `usage_cost` → `(0, known=False)`, taxminda
"narxi noma'lum", ilova tasdiq so'raydi (chegara qancha bo'lishidan qat'i nazar). Taxmin so'rovga aslida ketadigan
sifat bo'yicha: `models.resolution_for` (omni, seedance va `estimates.video` bitta funksiya; model qo'llamaydigan sifat
720p ga almashadi va bu yozuvda ko'rsatiladi, masalan "480p → 720p"). Rasm narxi so'rovdagi o'lcham bo'yicha
(`openai_images.size_for`, `gemini.IMAGE_SIZE`). Testlar: `tests/test_prices.py` (har model × har sifat).

| Model | Sifat → narx | Tekshiruv |
|---|---|---|
| `gemini-omni-1.2-flash` | 360p $0.0232, 720p $0.0695, 1080p $0.1043, 4k $0.2085 / s | $12 / 1M video token × 1 931 / 5 792 / 8 688 / 17 376 token/s (Google narx sahifasi; rasmiy sahifaning faqat eski keshi ochildi, raqamlar sahifaning bir necha nusxasidan). 1080p va 4k — upscale. 480p yo'q |
| `dreamina-seedance-2-6-261215` | 720p $11.70, 1080p $12.80, 4k $5.20 / 1M token | BytePlus ModelArk narx sahifasi (video kirishsiz). 480p qo'llanmaydi |
| `dreamina-seedance-2-6-flash-261215` | 720p $4.70, 1080p $4.20 / 1M token | BytePlus misoli: 5 s 720p ≈ $0.51, 1080p ≈ $1.02. **480p narxi manbalarda bir xil emas → noma'lum** |
| `dreamina-seedance-2-5-260628` | 480p / 720p $10.70, 1080p $11.70 / 1M token | BytePlus misoli: 5 s 480p $0.514, 720p $1.156 |
| `dreamina-seedance-2-5-flash-261115` | 480p / 720p $7.00 / 1M token | BytePlus misoli: 5 s 480p $0.34, 720p $0.76. 1080p yo'q |
| `gemini-nano-banana-2.1` | 1K $0.0336, 2K $0.0504, 4K $0.113 / rasm | ilova `imageSize` bermaydi → 1K |
| `gemini-2.5-flash-image` | 1K $0.039 / rasm | boshqa o'lcham — noma'lum |
| `gpt-image-2.6-flare` / `-sunburst` | 1024x1024 va 1536x1024: low … max (OpenAI hisoblagichi, $30 / 1M chiqish tokeni) | **Ilova 16:9 uchun 1536x864, 9:16 uchun 864x1536 so'raydi — bu o'lchamlar narx jadvalida yo'q → noma'lum** |

Video tokenlari: `w × h × 24 × s / 1024` (480p = 854×480, 720p = 1280×720, 1080p = 1920×1080, 4k = 3840×2160);
provayder qaytargan `completion_tokens` bo'lsa, o'shasi olinadi.

## 6. Vazifa va qadam dvigateli, SQLite (D bandi)

`studio.db` (SQLite, `journal_mode=WAL`, `busy_timeout`), sxema versiyasi `PRAGMA user_version`.

```
jobs(id, kind, title, status, progress, message, params_json, result_json, error,
     cost_estimate_usd, cost_approved_usd, cost_spent_usd, created_at, updated_at)
     status: queued | running | waiting_approval | interrupted | done | error | cancelled
steps(id, job_id, key UNIQUE(job_id,key), kind, status, provider, model,
      external_id, attempt, output_json, cost_usd, error, started_at, finished_at)
      key misol: "scene:3a9f:video", "scene:3a9f:voice", "montage" (montaj ichki bo'laklari o'z keshida, §8)
      status: pending | submitted | done | error
assets(id, filename, kind, source, prompt, size, meta_json, created_at)   -- assets.json o'rniga
cost_ledger(id, job_id, step_id, provider, model, unit, quantity, usd, created_at)
```

Qadam bajarilishi (`steps.run(job, key, fn)`):

1. Qadam `done` bo'lsa — saqlangan natija qaytadi, **pul sarflanmaydi**.
2. Qadam `submitted` va `external_id` bor bo'lsa (Seedance task, Gemini background interaction) — yangi so'rov yuborilmaydi, eski vazifa so'raladi (poll).
3. Aks holda: pullik chaqiruvdan **oldin** `submitted` yoziladi, tashqi id kelishi bilan saqlanadi, natija fayl sifatida saqlanib `done` bo'ladi, sahnaga biriktiriladi.

Server yoqilganda: `running` vazifalar `interrupted` bo'ladi va (standart `AUTO_RESUME=true`) avtomatik davom etadi;
`AUTO_RESUME=false` bo'lsa — `POST /api/jobs/{id}/resume` ("Davom ettirish" tugmasi). Tayyor qadamlar o'tkazib yuboriladi.
Davom ettiriladigan vazifalar `@jobs.runner("nom")` bilan ro'yxatdan o'tgan va JSON `params` bilan saqlanadi
(script, scene, produce, video, scenes, montage). YouTube/Instagram'ga yuklash davom ettirilmaydi ("interrupted").
Cheklov: Gemini Omni, rasm va ovoz so'rovlari sinxron; server aynan shu so'rov paytida o'chsa, o'sha bitta qadam qayta
yuboriladi (Seedance'da esa vazifa id saqlanadi va qayta to'lanmaydi). Loyihalar JSON'da qoladi (oson ko'rish va zaxiralash uchun), sahna ↔ fayl bog'lanishi qadam natijasidan qayta tiklanadi.

v0.2 da: vazifalar faqat xotirada (`jobs._jobs`), qayta yoqilganda yo'qoladi; `assets.json` har yozishda to'liq qayta yoziladi.

## 7. Narx, tasdiq va hisob (yangi)

- `costs.estimate(project, request)` — reestrdagi narxlar bo'yicha har sahna/qadam uchun taxmin: matn tokenlari (taxminiy), rasm soni, ovoz belgilari, video soniyalari, rezolyutsiya. Tayyor qadamlar hisobga olinmaydi.
- `POST /api/studio/projects/{id}/estimate` → taxmin + `estimate_id`.
- `POST …/produce` pullik qadam bo'lsa `approved_estimate_id` siz **ishga tushmaydi** (409, taxmin bilan). UI oynada jadval ko'rsatadi: "Taxminan $X. Davom etasizmi?"
- Ish davomida sarf `cost_ledger` ga yoziladi (javobdagi `usage` bo'lsa undan, bo'lmasa taxmindan). Tasdiqlangan summadan 20% oshsa vazifa `waiting_approval` ga o'tadi.
- Ish oxirida: "Taxminiy sarf: $Y (provayder bo'yicha)". Bu **taxmin**; haqiqiy summa provayder kabinetida — UI shuni yozadi.

## 8. Montaj quvuri (C bandi)

```
reja (plan_timeline): N_i kadr, d_i o'tish, S_i = S_{i-1} + N_{i-1} - d_i, ovoz sig'masa N_i uzaytiriladi
   │
   ├─ har klip (bitta ffmpeg): normallash → bosh (d_i) | tana | dum (d_{i+1}) — video .mp4 + PCM .wav
   │     tana: yakuniy sifat (crf 20) + subtitr shu yerda yoziladi (setpts=+S_i → libass → qaytariladi)
   │     bosh/dum: oraliq (crf 12), o'tishdan keyin o'chiriladi
   ├─ har o'tish (bitta ffmpeg): xfade(dum_{i-1}, bosh_i) + afade/amix, subtitr bilan
   ├─ video: concat demuxer, `-c copy` (tana_0, o'tish_1, tana_1, …)
   ├─ audio: WAV lar Python'da namunama-namuna ulanadi (1600 namuna = 1 kadr) → musiqa (takror, oxirida so'nadi) → AAC bir marta
   └─ subtitr: SRT shu rejadan; yonidagi .srt teglarsiz, videoga yoziladigani `<font face>` bilan
```

- **Subtitr siljishi:** v0.2 da SRT `sum(durations)` bo'yicha (160 s), film esa `sum - o'tishlar` (150,5 s). Endi ikkisi bitta rejadan. Subtitr klip to'liq ko'rinadigan oraliqda (o'tishlarda yo'q), diktor bo'lsa ovoz davomida.
- **Diktor:** `acrossfade` keyingi sahna ovozining birinchi 0,5 s ni pasaytirar edi. Endi diktor ovozi `adelay` bilan d_i ga kechiktiriladi; sig'maslik uchun klip N_i >= d_i + ovoz + d_{i+1} gacha uzaytiriladi.
- **Katta film:** o'lchandi (PROGRESS.md, 5-bosqich): bitta `filter_complex` 40 klipda 8,3 GB, 150 klipga sig'maydi; bo'lakli usul 150 klipda 727 MB, 11,4 daqiqa (2 CPU).
- **Kesh va davom ettirish:** bo'laklar `<data>/cache/montage/<spec kaliti>/` da, buyruq natijalari `.part` nomida yoziladi va muvaffaqiyatdan keyin ko'chiriladi, `<nom>.done` belgisi bilan. Montaj qadami (`jobs` dagi "montage") qayta ishga tushsa, tayyor bo'laklar qayta kodlanmaydi. Bir xil montaj parallel bosilsa — qulf bilan navbat.
- **Harflar:** `src/ai_content_studio/fonts/` (OFL) → `<data>/cache/fonts/` ga bir marta ko'chiriladi. ffmpeg ish papkasida (`cwd`) nisbiy yo'llar bilan chaqiriladi (`subtitles=filename=subs.srt:fontsdir=../../fonts`) — Windows yo'llaridagi `:` `\` `'` ni filtr ichida qochirish kerak emas. Arab va CJK bo'laklari `<font face>` bilan aniq shriftga o'raladi (libass fallback'iga suyanilmaydi). CJK matni belgi bo'yicha bo'linadi.
- **ffprobe yo'q:** `ffmpeg_utils.media_info(path)` — `ffmpeg -hide_banner -i path` chiqishidan `Duration:` va `Stream ... Audio:` o'qiladi; `count_frames` (to'liq dekod) testlar uchun; `has_filter("subtitles")` — libass bo'lmasa subtitr videoga yozilmaydi, ogohlantirish qaytadi.

## 9. Yangi imkoniyatlar

- **Qahramon bir xilligi:** ssenariydagi har qahramonga namuna rasm (`character_refs`: name → asset_id), oq fonda, to'liq bo'y. Sahna rasmida shu sahnadagi qahramonlarning namunalari rasm kirishi sifatida beriladi (Gemini rasm: `inlineData` qismlari; OpenAI: `/v1/images/edits` rasm kirishlari). Ssenariy sxemasiga sahnadagi qahramonlar ro'yxati (`characters_in_scene`) qo'shiladi.
- **Rasmdan video:** sahna kadri bo'lsa, u videoning birinchi kadri bo'ladi: Seedance `content[].role = "first_frame"` (+ `ratio: adaptive`), Gemini Omni `input` ga rasm + prompt. Kadr yo'q bo'lsa avval rasm yaratiladi (narx taxminiga qo'shiladi). Kadrsiz Omni so'roviga qahramon namunalari beriladi.
- **Narx taxmini va tasdiq (`estimates.py`):** pullik endpoint → `Item` lar (kalit, tur, provayder, model, usd, narx ma'lummi, demo) → `summarize` → `require(approved_usd)`. Tasdiq yetarli bo'lmasa 409 `{"code": "cost_approval_required", "estimate"}`; veb shu javobda oyna ochib, so'rovni `approved_usd` bilan qayta yuboradi. `dry_run=true` — faqat taxmin. Taxmin va sarf bitta formula (`costs.usage_cost`) bilan. Vazifa yozuvida `cost_estimate_usd`, `cost_approved_usd`; natijada `jobs.cost_summary` (sarflangan, turi bo'yicha). Qayta yoqilgan vazifa qayta tasdiq so'ramaydi.

## 10. Veb va Android

- `next build` (`output: "export"`) → `web/out` → paketga `ai_content_studio/web`. FastAPI: `StaticFiles(html=True)`, `/api` va `/media` dan keyin ulanadi.
- Brauzerda backend manzili standart holda `window.location.origin` (bir xil manba, CORS kerak emas). APK'da Sozlamalardagi manzil va token ishlatiladi.
- Yangi UI qismlari: Sozlamalar → "Modellar" (rol bo'yicha tanlash, holat va yopilish sanasi), narx tasdiqlash oynasi, "Davom ettirish" tugmasi, qahramonlar namunasi bloki, sarf xulosasi. Matnlar uz / ru / en.
- Pullik so'rovlar faqat `paidPost` orqali (409 → `CostDialog` → `approved_usd` bilan qayta). Token: CLI brauzerni `#token=` bilan ochadi, `settings.ts` uni modul yuklanishida oladi.
- APK: GitHub Actions'da `assembleRelease`, kalit (keystore) GitHub Secrets'da. Keystore'ni Siz yaratasiz va saqlaysiz.

## 11. Testlar va CI

- `tests/test_models.py` (A), `tests/test_security.py` (B), `tests/test_montage.py` (C), `tests/test_resume.py` (D), `tests/test_features.py`, mavjud API/studiya testlari.
- Tashqi API'lar `httpx.MockTransport` bilan almashtiriladi: so'rov tuzilishi tekshiriladi, pul sarflanmaydi.
- FFmpeg faqat `imageio-ffmpeg` dan olinadi (testda tizim ffmpeg/ffprobe PATH'dan olib tashlanadi).
- GitHub Actions: Ubuntu + Windows, Python 3.11–3.13; Windows'da "toza" tekshiruv: wheel o'rnatiladi, Node/ffmpeg PATH'dan olinadi, `ai-content-studio --no-browser` ishga tushib `/` va `/api/health` tekshiriladi.
