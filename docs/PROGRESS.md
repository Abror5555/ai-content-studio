# v0.3 jarayoni

| Bosqich | Holat | Testlar | Izoh |
|---|---|---|---|
| 0. Tayyorgarlik | ✅ bajarildi | v0.2: 9/9 | v0.3 branch, modellar tekshirildi, imageio-ffmpeg filtrlari tasdiqlandi |
| 1. Paket tuzilmasi | ✅ bajarildi | 29/29 | `src/ai_content_studio`, pyproject, CLI, ma'lumotlar papkasi, ffprobe'siz FFmpeg, veb'ni FastAPI beradi |
| 2. Xavfsizlik (B) | ✅ bajarildi | 67/67 (38 tasi xavfsizlik) | XSS, Host, Origin, tarmoqda token majburiy, kalit tahriri, 600 huquq |
| 3. Modellar (A) | ✅ bajarildi | 91/91 (24 tasi modellar) | `models.py` reestri, Sozlamalar API, yangi API'lar (Interactions), yopilgan model xabari |
| 4. SQLite (D) | ✅ bajarildi | 99/99 (8 tasi davom ettirish) | `studio.db`: jobs, steps, assets, cost_ledger; avtomatik davom ettirish |
| 5. Montaj (C) | ✅ bajarildi | 113/113 (14 tasi montaj) | Vaqt chizig'i, bo'lakli yig'ish (xotira o'zgarmas), subtitr siljishi tuzatildi, diktor o'tishda yutilmaydi, 3 yozuv tizimi shrifti |
| 6. Yangi imkoniyatlar | ✅ bajarildi | 125/125 (12 tasi yangi imkoniyatlar) | Qahramon namunalari, rasmdan video, narx taxmini + tasdiq (409), sarf xulosasi |
| 7. Veb | ✅ bajarildi | 126/126; `tsc` + `next build` toza | Narx oynasi, Modellar bo'limi, qahramonlar bloki, davom ettirish, sarf, uz/ru/en, `#token=` |
| 8. PyPI va CI | ✅ bajarildi (CI GitHub'da hali ishlamagan) | 126/126; wheel + toza venv smoke (Linux) | `hatch_build.py` (web/out → wheel), tests.yml, publish.yml, `scripts/smoke.py` |
| 9. APK | ✅ tayyorlandi (yig'ib ko'rilmagan) | — | `android.yml`, imzo GitHub Secrets'dan, `docs/RELEASE.md` |
| 10. Ochiq kod | ✅ bajarildi | 133/133 (7 tasi hujjatlar) | README uz/en, CHANGELOG, SECURITY, MIT LICENSE, ilovadan olingan 1920×1080 skrinshotlar, git tarixida kalit qidiruvi (detect-secrets + regex: 12 commit, 304 blob — faqat testdagi soxta kalitlar), telefon toshishi tuzatildi |
| 11. Video material | ◐ qisman | — | `docs/video/BRIEF.md` (o'lchangan raqamlar), 9 skrinshot; multfilm — haqiqiy kalit va ruxsatingiz kerak |
| 12. Yakuniy | ✅ | 133/133 | Bajarilganlik ro'yxati quyida, `docs/REAL_KEYS_TEST.md` (sinov ro'yxati va narx) |
| 13. Mustaqil tekshiruv tuzatishlari | ✅ bajarildi | 266/266 (119 narx, 12 reliz) | Har sifat narxi alohida, noma'lum narx → tasdiq; publish.yml teg/versiya himoyasi; README to'liq https; telefon 390 px; git-sync.bat `.github` ni tiklaydi |
| 14. Reliz 0.3.0 | ◐ tayyorlandi | GitHub CI: Linux va Windows yashil | Versiya 0.3.0, README'da beta holati, APK ishi `ANDROID_RELEASE` bilan yoqiladi. Haqiqiy kalitlar bilan sinov egasining qarori bilan qoldirildi |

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

## 5-bosqich tafsilotlari (2026-12-31)

O'lchovlar (konteyner: 2 CPU, 15 GB RAM; imageio-ffmpeg 9.0.2; sintetik 8 s lik 1080p klip, hammasi fade):

| Usul | Klip | Film | Vaqt | Eng katta xotira (bitta ffmpeg) |
|---|---|---|---|---|
| v0.2: bitta `filter_complex` | 10 | 75,5 s | 41,3 s | 2 281 MB |
| v0.2: bitta `filter_complex` | 40 | 300,5 s | 172,3 s | 8 329 MB |
| v0.2: bitta `filter_complex` | 150 | — | ishga tushirilmadi | ~31 GB bo'lishi kerak (chiziqli: ~208 MB/klip) — 15 GB ga sig'maydi |
| v0.3: bo'lakli, subtitr yozilgan | 10 | 75,5 s | 46,2 s | 727 MB |
| v0.3: bo'lakli, subtitr yozilgan | 150 | 1125,5 s (18 daq 45,5 s) | 686,3 s (11,4 daq) | 727 MB |

- 150 klipli filmda: kadrlar soni 33 765 (kutilgani 150·240 − 149·15 = 33 765), oxirgi subtitr 00:18:45,500 da
  tugaydi = film oxiri. Kesh papkasi eng ko'pi 2,0 GB, natija fayli 870 MB. Takrorlash: `scripts/bench_montage.py`.
- 20×8 s + 19 fade: film 150,5 s (4 515 kadr), audio 150,5 s, oxirgi subtitr 150,5 s da tugaydi (v0.2 da 160 s).
- Diktor ovozi kirish o'tishidan keyin boshlanadi: testda 2-klip 1,5 s da boshlanadi, ovoz aniq 2,000 s da (±2 ms).
  Ovoz sig'masa klip uzaytiriladi (`extended_clips`).
- Montaj uzilsa: tayyor bo'laklar qayta kodlanmaydi (testda 4 klip + 2 o'tish qayta ishlatildi), muvaffaqiyatdan
  keyin kesh o'chiriladi, 3 kundan eski kesh papkalari tozalanadi.
- Shriftlar paket ichida: Noto Sans Medium (lotin, o'zbek ʻ, kirill), Noto Sans Arabic Medium, Noto Sans SC Medium
  (xitoy/yapon kana), OFL. Tizim shriftlarisiz (bo'sh fontconfig) libass jurnalida "Glyph not found" yo'q; teglarsiz
  nazorat sinovida arab va xitoy matni kvadratchalar bo'lib chiqdi (1 692 ogohlantirish) — test ma'noli.
  Kadrlar ko'z bilan tekshirildi (16:9 va 9:16): arab matni ulangan, o'ngdan chapga; arab shrifti 1,3 baravar kattaroq.
- Windows uchun imageio-ffmpeg 0.8.2 binari konfiguratsiyasida `--enable-libass --enable-fontconfig --enable-libfreetype
  --enable-libharfbuzz --enable-libfribidi --enable-libx264` bor (exe ichidan o'qildi; ishga tushirib ko'rilmadi).
- Musiqa endi film oxirigacha takrorlanadi (oldin tugagach jim edi) va oxirida 2 s so'nadi; `amix normalize=0`
  (oldin diktor ovozi ham 2 baravar pasayardi).
- Koreys (hangul) va devanagari uchun shrift yo'q — ular tizim shriftiga qoladi.

## 6-bosqich tafsilotlari (2026-12-31)

- **Qahramonlar:** ssenariy sxemasida har sahnaga `characters` (nomlar) qo'shildi; loyihada qahramon =
  `{name, description, ref_asset_id}`. Namuna: `POST /api/studio/projects/{id}/characters/{i}/ref` (oq fon, to'liq bo'y,
  9:16) yoki o'z rasmingizni yuklab `PUT /projects/{id}` (`characters[i].ref_asset_id`). Sahna rasmi so'roviga shu
  sahnadagi qahramonlar namunasi qo'shiladi (Gemini: `inlineData` matndan oldin; OpenAI: `/v1/images/edits`).
  Ro'yxat bo'sh bo'lsa, nomi matnda uchragan qahramonlar olinadi. "To'liq tayyorlash" namunasi yo'q qahramonlarga avval
  namuna yaratadi (`character_refs`, o'chirsa bo'ladi).
- **Rasmdan video** (`image_to_video`, standart yoqilgan): sahna kadri videoning birinchi kadri. Seedance: `content[]`
  da `role: first_frame` (base64 data URL) + `ratio: adaptive`; Omni: `input` da rasm + "birinchi kadrdan boshlang"
  matni. Kadr yo'q bo'lsa avval rasm yaratiladi (narxga qo'shiladi). Testda yuborilgan kadr baytma-bayt sahna rasmi bilan
  bir xil.
- **Narx:** `estimates.py`. Barcha pullik endpointlar (ssenariy, reja, prompt, metama'lumot, rasm, video, sahna,
  qahramon, to'liq tayyorlash): `dry_run` — faqat taxmin; kalit bor va `approved_usd` yetarli emas — 409
  `cost_approval_required` + taxmin (har qadam, turi bo'yicha). Kalit yo'q (demo) — $0, tasdiq so'ralmaydi. Narxi
  reestrda yo'q pullik ish (masalan OpenAI TTS) — summasi kichik bo'lsa ham tasdiq so'raladi. Tayyor qismlar (bor
  ovoz/rasm/video, namunasi bor qahramon) taxminga kirmaydi. `COST_CONFIRM_ABOVE_USD` — shu summagacha tasdiqsiz
  (standart 0). Yopilgan model taxminda ham 409 `model_unavailable` (umumiy ishlovchi `main.py` da).
- **Sarf:** vazifa natijasida `cost` = taxmin, tasdiqlangan, sarflangan (cost_ledger, reestr narxlari bo'yicha),
  turi bo'yicha. Testda 3 sahna × Seedance Flash 100 000 token = $1.41, ledger yig'indisi bilan bir xil.
- Taxmin cheklovlari: diktor uzunligi 2,3 so'z/s deb olinadi; ssenariy chiqishi `1500 + 450 × sahna` token;
  namuna rasmlarning kirish tokenlari (Gemini) va OpenAI edits'dagi kirish rasmlari narxi hisobga olinmagan.

## 7-bosqich tafsilotlari (2026-12-31)

- `paidPost` (web/src/lib/api.ts): server 409 `cost_approval_required` qaytarsa narx oynasi (`CostDialog`) ochiladi:
  jami, turi bo'yicha, har pullik qadam (model, narx), demo qadamlar soni, narxi noma'lum qadamlar ogohlantirishi.
  "Tasdiqlash" — so'rov `approved_usd` bilan qayta ketadi; "Bekor qilish" — hech narsa boshlanmaydi (sinovda vazifalar
  ro'yxati o'zgarmadi). Ishlatiladi: ssenariy, sahna amallari, qahramon namunasi, to'liq tayyorlash, rasm, video,
  metama'lumot.
- Studiya: "Qahramonlar" bloki (namuna rasm, "Namuna chizish", "O'z rasmim", ism/tavsif tahriri), sahnada qahramon
  belgilari, "Sahna rasmidan boshlash" (image_to_video), "Narxni ko'rish" (dry_run), ish oxirida "Sarflandi: $…".
  Standart ovoz endi Gemini TTS.
- Sozlamalar → "Modellar": har rol uchun tanlov, standart/.env/sozlamadan belgisi, yopilish sanasi, narx; yopilgan
  model tanlanmaydi; tahrir huquqi bo'lmasa faqat ko'rish.
- To'xtagan vazifalar: yuqorida banner va bosh sahifadagi vazifalar ro'yxatida "Davom ettirish". Jonli sinov:
  produce paytida `kill -9`, `AUTO_RESUME=false` bilan qayta yoqish → banner → bosish → vazifa `done`, `attempts=2`.
- `ai-content-studio` token bilan ishga tushsa brauzer `…/#token=…` bilan ochiladi; veb tokenni birinchi so'rovdan
  oldin saqlaydi va manzildan o'chiradi (`#` qismi serverga yuborilmaydi).
- "veo" frontenddan olib tashlandi (Gemini Omni), eskirgan matnlar (gpt-image-1, Veo, Seedance 2.5, start-backend.bat)
  yangilandi; model nomlari UI matnlarida yozilmaydi, reestrdan keladi.
- Tekshiruv: Chrome (headless) bilan studiya, narx oynasi, banner, Modellar sahifasi uz/ru/en da ochildi, konsolda
  xato yo'q (409 — kutilgan tasdiq javobi).

## 8-bosqich tafsilotlari (2026-12-31)

- `hatch_build.py`: wheel yig'ilganda `web/out` → `ai_content_studio/web` (`ACS_REQUIRE_WEB=1` bo'lsa web/out siz
  xato). sdist `web/out` ni ham oladi — sdist'dan yig'ilgan wheel'da ham veb bor. `pip install -e .` da veb repo'dagi
  `web/out` dan beriladi.
- Natija: wheel 7,2 MB (115 fayl: 64 veb, 3 shrift + litsenziya), sdist 7,1 MB, `node_modules`/`android` yo'q,
  `twine check --strict` — PASSED. PyPI'da `ai-content-studio` nomi bo'sh (1-bosqichda tekshirilgan).
- `scripts/smoke.py`: o'rnatilgan paketni bo'sh ma'lumotlar papkasi, kalitlarsiz, PATH'da Node va FFmpeg yo'q holda
  ishga tushiradi; `/api/health` (ffmpeg — imageio'dan), `/`, `/studio/`, `/settings/`, so'ng demo rejimda mavzu →
  ssenariy → to'liq tayyorlash → montaj (subtitr yozilgan) → mp4 yuklab olish. Konteynerda yangi venv + wheel bilan:
  23,5 s lik 1080×1920 film, SMOKE OK.
- `.github/workflows/tests.yml`: pytest (Ubuntu 3.11/3.12/3.13, Windows 3.11/3.13), veb (`tsc`, `next build`),
  smoke (Windows va Ubuntu: wheel → toza venv → smoke.py). `publish.yml`: Release chiqqanda veb + testlar + build +
  `twine check`, keyin `environment: pypi`, `id-token: write`, `pypa/gh-action-pypi-publish@release/v1`
  (uzdublyaj namunasi). Action versiyalari uzdublyaj bilan bir xil; `setup-node@v7` rasmiy README'dan.
- `imageio-ffmpeg>=0.8.2` (Linux va Windows binarlari shu versiyada tekshirilgan).

## 9-bosqich tafsilotlari (2026-12-31)

- `web/android/app/build.gradle`: release imzosi va versiya muhit o'zgaruvchilaridan (`ANDROID_KEYSTORE_FILE`,
  `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, `ANDROID_KEY_PASSWORD`, `ANDROID_VERSION_CODE/NAME`). Kalit va
  parollar repo'da yo'q; o'zgaruvchilar bo'lmasa release imzosiz yig'iladi.
- `.github/workflows/android.yml`: Release chiqqanda veb → `cap sync` → JDK 21 → keystore secret'dan → `assembleRelease`
  → `apksigner verify` → APK va `.sha256` Release'ga (`gh release upload`). Qo'lda ishga tushirsa — faqat artifact.
  Teg `v0.3.0` → versionName 0.3.0, versionCode 300. Keystore fayli oxirida o'chiriladi.
- `docs/RELEASE.md`: PyPI Trusted Publisher, keystore yaratish (keytool + base64), GitHub Secrets, reliz qadamlari.
- **Sinalmagan:** APK yig'ilishi. Konteynerda Gradle va Maven Central serverlari tarmoq sozlamalarida yopiq, shuning
  uchun `assembleRelease` bu yerda ishga tushirilmadi. Birinchi sinov — GitHub'da qo'lda "Run workflow".

## 10-bosqich tafsilotlari (2026-12-31)

- `README.md` (o'zbekcha) va `README.en.md`: o'rnatish (`pip install` + bitta buyruq), ma'lumotlar papkasi, kalitlar,
  cheklovlar, telefon/tarmoq (token), v0.2 dan o'tish, ishlab chiqish. Eskirgan ko'rsatmalar (requirements.txt,
  backend/, Veo, Seedance 2.5) olib tashlandi — `tests/test_docs.py` tekshiradi.
- `CHANGELOG.md` (0.3.0), `SECURITY.md` (xabar berish yo'li, himoya qanday ishlaydi, Windows'da `chmod` cheklovi).
- SVG chizmalar (`banner.svg`, `ui-desktop.svg`, `ui-mobile.svg` — soxta interfeys rasmlari) o'chirildi;
  `pipeline.svg` diagramma sifatida qoldi va yangilandi (Veo → Omni/Seedance). O'rniga ilovaning o'zidan olingan
  `docs/video/screenshots/` — 8 ta 1920×1080 (o'zbekcha UI, demo rejim, kalit ko'rinmaydi) + 1 ta telefon (412×915 @2x).
- Skrinshot paytida topilgan xatolar tuzatildi: telefon ekranida bosh sahifa, studiya va video sahifalari gorizontal
  toshib ketardi (grid `minmax(0, 1fr)`, `min-width: 0`) — 9 sahifa 412 px da tekshirildi, toshish yo'q; server tez qayta
  yoqilganda port TIME_WAIT sababli "band" deyilardi (Linux/macOS: `SO_REUSEADDR`).
- **Tarix skaneri:** gitleaks binarini yuklab bo'lmadi (GitHub API bu sessiyada yopiq). O'rniga butun tarix (12 commit,
  barcha branch/teg, 304 blob, 29 tasi binar — o'tkazildi) har bir fayl versiyasi `detect-secrets` 1.5.0 va qo'shimcha
  regex'lar (Anthropic/OpenAI/Google/AWS/GitHub kalitlari, OAuth token, private key, JWT, telefon raqami, email,
  Windows foydalanuvchi yo'li) bilan tekshirildi. Topilgani: faqat testdagi soxta `sk-test-…`, `package-lock.json`
  dagi integrity xeshlari va i18n'dagi "key" so'zli yorliqlar. Haqiqiy kalit, telefon raqami yoki shaxsiy yo'l yo'q.
  Ochiq ma'lumot: commit muallifi (ism, email), GitHub nomi, `uz.abror.aicontentstudio` ilova ID'si.

## 13-bosqich: mustaqil tekshiruv tuzatishlari (2026-12-31)

1. **Narx (models.py, costs.py).** Gemini Omni 1.2 Flash: 360p $0.0232, 720p $0.0695, 1080p $0.1043, 4k $0.2085 / s
   ($12 / 1M video token × token/s; manba va tekshiruv `ARCHITECTURE.md` §5). `costs._rate` endi faqat aniq kalit:
   jadvalda yo'q sifat/o'lcham → `(0, known=False)`, taxminda "narxi noma'lum", tasdiq so'raladi (chegara yuqori
   bo'lsa ham). Barcha per_second / video_tokens / per_image modellari tekshirildi:
   - Seedance 2.6 Flash 1080p $8.20 → **$4.20** (BytePlus misoli 5 s ≈ $1.02); 480p narxi manbalarda turlicha → noma'lum.
   - Seedance 2.5 480p $10.70 tasdiqlandi (misol 5 s $0.514); 2.5 Flash 480p/720p $7.00 (misol $0.34 / $0.76).
   - OpenAI rasm: jadval endi o'lcham bo'yicha (`1024x1024`, `1536x1024`). Ilova so'raydigan 1536x864 / 864x1536 jadvalda
     yo'q → noma'lum (avval jimgina "wide" = 1536x1024 narxi olinardi).
   - Gemini rasm: so'rovda `imageSize` yo'q → 1K narxi; boshqa o'lcham noma'lum.
   - Taxmin aslida yuboriladigan sifat bo'yicha: `models.resolution_for` (omni, seedance, `estimates.video`), yozuvda
     "480p → 720p". Narx oynasida noma'lum qator "narxi noma'lum", jami "$X + ?". Sozlamalar → Modellar har sifat narxini ko'rsatadi.
   - `tests/test_prices.py`: 119 test (har model × har sifat/o'lcham × sifat darajasi, provayder misollari, so'rov = taxmin).
   - `docs/REAL_KEYS_TEST.md` qayta hisoblandi: 36 s multfilm Omni bilan $2.69 → $2.67; Omni 5 s 720p $0.35 (0.3475).
2. **publish.yml.** Release'da birinchi qadam `scripts/check_release_version.py "$TAG"`: teg (`v` siz) ≠ `__version__`
   yoki versiyada dev/a/b/rc bo'lsa to'xtaydi; build'dan keyin `--dist dist` bilan fayl versiyalari ham tekshiriladi.
   `publish` job faqat `github.event_name == 'release'` da — `workflow_dispatch` faqat yig'ib tekshiradi.
   Hozirgi `0.3.0.dev0` bilan skript to'xtatadi (sinab ko'rildi). `tests/test_release.py`: 12 test.
3. **README.** Rasmlar `https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/...` (SVG `?sanitize=true`),
   havolalar `https://github.com/Abror5555/ai-content-studio/blob|tree/main/...`. `twine check --strict` o'tdi.
4. **Telefon.** `.notice`, `.error`, `.offline-bar`, `.resume-bar`, `.cost-line`, tugmalar ichidagi belgilar
   `flex-shrink: 0` (390 px da 5.7–10.3 px → 16 px, o'lchandi). Sozlash oynasi (≤ 860 px): [Orqaga][Boshlash/Keyingi →]
   bitta qatorda, asosiy tugma qatorni to'ldiradi, "Demo rejimida davom etish" ostida havola ko'rinishida (390 va 360 px,
   4 qadam tekshirildi). `07-modellar.png`, `09-telefon.png` qayta olindi.
5. **Sinxron.** `git-sync.bat` endi diskda yo'q `.github\...` fayllarini commit'dan tiklaydi (faqat yo'qlarini).

## Yakuniy tekshiruv (topshiriqdagi mezonlar)

| Mezon | Holat | Dalil |
|---|---|---|
| 1. Toza Windows (Node/FFmpeg'siz): `pip install` + bitta buyruq | ◐ Linux'da tekshirildi; Windows'da hali yo'q | `scripts/smoke.py` toza venv'da OK; Windows smoke `tests.yml` da tayyor, GitHub'da ishga tushirilmagan; Windows FFmpeg binarida libass/x264 bor (konfiguratsiya satri) |
| 2. Demo rejim: mavzudan filmgacha xatosiz | ✅ | smoke: 23,5 s 1080×1920 film; jonli UI sinovi; `test_studio.py` |
| 3. A–D har biriga testlar, hammasi o'tadi | ✅ | A 24 (+ narx 119), B 37, C 14, D 8; jami 266/266 |
| 4. Haqiqiy kalit bilan sinov ro'yxati va narxi | ✅ | `docs/REAL_KEYS_TEST.md`: 1-bo'lim ~$1.15, 36 s multfilm Omni bilan ~$2.67 |
| Ochiq kod: LICENSE, README uz/en, CHANGELOG, SECURITY, CI | ✅ | repo ildizi, `.github/workflows/` |
| Kalit/shaxsiy ma'lumot tekshiruvi (git tarixi) | ✅ | detect-secrets + regex, 12 commit, 304 blob, topilmadi |
| Imzolangan APK | ◐ workflow tayyor, yig'ilmagan | `android.yml`, `docs/RELEASE.md`; keystore'ni Siz yaratasiz |
| PyPI | ◐ tayyor, chiqarilmagan | Sizning ruxsatingiz bilan Release orqali |
| Video material: multfilm 16:9 / 9:16 | ✗ hali yo'q | haqiqiy kalit va ruxsatingiz kerak |

Ruxsatsiz qilinmagan: repo ochiq qilinmadi, `main` ga qo'shilmadi, push qilinmadi, PyPI'ga chiqarilmadi, pullik API
so'rovi yuborilmadi, git tarixi qayta yozilmadi.

## Sinalmagan narsalar

- Haqiqiy kalitlar bilan hech bir provayder hali sinalmagan (so'rov formatlari hujjat va mock bo'yicha).
- Qahramon bir xilligi (namuna rasm bilan) va rasmdan video natijasining sifati faqat haqiqiy kalit bilan ko'rinadi.
- Gemini Omni uzun so'rovni `background` rejimda yuborish (qayta yoqilganda davom ettirish uchun) hujjatda aniq emas; hozir sinxron.
- imageio-ffmpeg'ning Windows binari faqat konfiguratsiya satri bo'yicha tekshirilgan, Windows'da montaj hali ishga tushirilmagan.
- `ai-content-studio` buyrug'i Windows'da hali ishga tushirib ko'rilmagan (tests.yml dagi Windows smoke shuni tekshiradi, lekin
  GitHub'ga push qilinmagani uchun CI hali ishlamagan).
- Brauzerni avtomatik ochish (`webbrowser.open`) konteynerda sinab bo'lmaydi.
- README'dagi to'liq manzilli rasmlar repo ochiq bo'lmaguncha va `main` ga qo'shilmaguncha hech qayerda ko'rinmaydi;
  SVG uchun `?sanitize=true` (to'g'ri Content-Type) ham shundan keyingina tekshiriladi.
- `publish.yml` dagi himoya GitHub'da ishga tushirilmagan: skript va workflow tuzilmasi lokal testlarda tekshirildi.
- Narxlar: Google va BytePlus rasmiy sahifalarining faqat eski keshi ochildi; raqamlar sahifalarning bir nechta
  nusxasi va provayderning o'z misollari (5 s klip narxi) bilan solishtirildi. Haqiqiy summa — provayder kabinetida.
- Yangilangan `git-sync.bat` (`.github` ni tiklash) Windows'da hali ishga tushirilmagan.
