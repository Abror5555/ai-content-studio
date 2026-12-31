# CLAUDE.md — AI Content Studio

## Muloqot
- Foydalanuvchi bilan faqat o'zbekcha, "Siz" deb, hurmat shaklida ("oching", "kiriting").
- Sinab ko'rilmagan narsani "ishlaydi" demang, alohida ayting.
- Kalitlarni chatda so'ramang; foydalanuvchi ularni ilovaga o'zi kiritadi.

## Ish tartibi
- Ish `v0.3` branch'ida. `main` ga tegilmaydi.
- Reja: `docs/PLAN.md`, arxitektura: `docs/ARCHITECTURE.md`, holat: `docs/PROGRESS.md`.
- Har bosqich oxirida: testlar → `CLAUDE.md` va `docs/PROGRESS.md` yangilanadi → commit.
- Kodni boshidan o'qimang, faqat vazifaga tegishli fayllarni oching.
- Model nomini xotiradan yozmang: rasmiy hujjatdan tekshiring, natijani `ARCHITECTURE.md` §5 ga yozing.

## Ruxsatsiz qilinmaydi
- Repo'ni ochiq qilish, `main` ga qo'shish, PyPI'ga chiqarish, pullik API so'rovi, git tarixini qayta yozish.

## Tuzilma (v0.3)
- `src/ai_content_studio/` — Python paketi (FastAPI). Buyruq: `ai-content-studio` (`cli.py`).
- `paths.py` — ma'lumotlar papkasi (platformdirs; `ACS_DATA_DIR` bilan o'zgartiriladi). Ishga tushirilgan papkaga yozilmaydi.
- `services/ffmpeg_utils.py` — FFmpeg'ga yagona kirish (imageio-ffmpeg, ffprobe'siz). Boshqa joyda `subprocess`/"ffmpeg" yozilmaydi (testi bor).
- `models.py` — MODEL REESTRI (yagona joy): rol → standart, holat, yopilish sanasi, narx. `models.require(role)` chaqiruvdan
  oldin, `models.check_response(...)` xatodan keyin. Boshqa faylda model nomi yozilmaydi (testi bor).
- `db.py` — SQLite (`studio.db`, WAL, oqim boshiga ulanish). `jobs.py` — vazifa/qadam dvigateli: `@jobs.runner` +
  `jobs.start(...)` (davom ettiriladi), `ctx.step(key, fn)` (bajarilgan qadam qayta ishlamaydi), `sctx.set_external(id)`.
  `storage.py` indeksi ham SQLite'da. Testlarda qayta yoqish: `jobs.wait_all(); db.reset_for_tests(); jobs.recover()`.
- `costs.py` — `usage_cost(entry)` reestr narxlari bo'yicha. NARX QOIDASI: faqat reestrda aniq yozilgan sifat/o'lcham;
  yo'q bo'lsa `(0, known=False)` → "narxi noma'lum" + tasdiq (boshqa sifat narxi olinmaydi, `tests/test_prices.py`).
  Video sifati: `models.resolution_for(spec, res)` (omni, seedance, `estimates.video` — bitta qoida). Rasm narxi so'rov
  o'lchami bo'yicha (`openai_images.size_for`, `gemini.IMAGE_SIZE`). Yangi narx — manbasi bilan `ARCHITECTURE.md` §5 ga. `estimates.py` — pullik endpoint oldidan taxmin:
  `Item` lar → `estimates.gate(items, approved_usd, dry_run)` (yetmasa 409 `cost_approval_required`),
  `jobs.start(..., **estimates.job_extra(est, approved))`, natijada `jobs.cost_summary(job_id)`. Yangi pullik
  endpoint qo'shilsa — so'rov modeli `CostApproval` dan meros oladi va gate'dan o'tadi.
- Studiya: qahramon `{name, description, ref_asset_id}`, sahnada `characters` (nomlar); sahna rasmi so'roviga
  namunalar (`_ref_bytes`); `image_to_video` — sahna rasmi videoning birinchi kadri. Qaysi qadam bajarilishi
  `_scene_needs` da (taxmin va ijro bitta qoida).
- `services/usage.py` — provayderlar sarfni yozadi (`usage.record`), vazifa `usage.collect()` bilan yig'adi.
- Video: `services/omni.py` (Gemini Omni, Interactions), `services/seedance.py`; `video_providers` ("veo" → "omni" alias).
- `services/montage.py` — `plan_timeline` (kadrlar, FPS 30, 1600 namuna/kadr) → har klip/o'tish alohida ffmpeg →
  concat `-c copy` + WAV ulash. Kesh: `<data>/cache/montage/<kalit>/` (`.done` belgilari). ffmpeg `cwd` = ish papkasi,
  filtrlarda faqat nisbiy yo'l. Shriftlar `fonts/` (OFL), arab/CJK `<font face>` bilan. O'lchov: `scripts/bench_montage.py`.
- `security.py` — Host/Origin/token middleware, `can_edit_secrets` (IP emas: token yoki to'liq lokal so'rov).
  Testlarda `client` fixture (conftest) Host/mijoz/server = 127.0.0.1 bilan ishlaydi.
- `routers/web.py` — paket ichidagi `web/` (Next.js `web/out` nusxasi) ni beradi; ishlab chiqishda `ACS_WEB_DIR`.
- `tests/` — pytest (`pytest` repo ildizidan). `web/` — Next.js manba, `web/android` — Capacitor.
- Veb: pullik so'rov faqat `paidPost` (lib/api.ts) bilan — 409 bo'lsa `CostDialog` ochiladi. Matnlar `src/i18n/{uz,ru,en}.ts`
  (uchalasida bir xil kalitlar, `tsc` tekshiradi). UI matnlarida model nomi yozilmaydi.

## Testlar
- Kalitsiz va pulsiz ishlaydi; tashqi API'lar mock qilinadi; FFmpeg imageio-ffmpeg'dan olinadi.
- Testda kalit qo'yilsa, pullik endpointga `approved_usd` bering (aks holda 409).
- Lokal (sessiya): `/home/claude/.venv-acs/bin/python -m pytest -q`.
- Veb: `cd web && npx tsc --noEmit && npx next build` → `web/out`.
- Reliz: `publish.yml` tegni `scripts/check_release_version.py` bilan tekshiradi (teg = `__version__`, `dev` emas);
  `workflow_dispatch` faqat yig'adi. `tests/test_release.py`.
- Paket: `ACS_REQUIRE_WEB=1 python -m build` (web/out wheel'ga `hatch_build.py` orqali kiradi); toza sinov:
  yangi venv'ga wheel o'rnatib `python scripts/smoke.py`. CI: `.github/workflows/tests.yml`, reliz: `publish.yml`.

## Hujjatlar
- README'larda nisbiy yo'l yo'q (PyPI): rasmlar `raw.githubusercontent.com/…/main/…` (SVG `?sanitize=true`),
  havolalar `github.com/…/blob|tree/main/…` — `tests/test_docs.py` ularni repo fayllariga qaytarib tekshiradi.
- `README.md` (uz), `README.en.md`, `CHANGELOG.md`, `SECURITY.md`, `docs/RELEASE.md` (PyPI, APK),
  `docs/REAL_KEYS_TEST.md` (pullik sinovlar narxi), `docs/video/BRIEF.md` (faqat o'lchangan raqamlar). Skrinshotlar:
  `docs/video/screenshots/` (1920×1080, `tests/test_docs.py` tekshiradi).

## Foydalanuvchi kompyuteri bilan sinxron
- Loyiha: `C:\my_project\mantajor\ai-content-studio`. U yerdagi `.git` ga masofadan yozib bo'lmaydi.
- Har bosqich oxirida: o'zgargan fayllar to'g'ridan-to'g'ri yoziladi + `.sync\v0.3.bundle` va `.sync\git-sync.bat`.
  Foydalanuvchi bat'ni ishga tushiradi: u `v0.3` branch'ini bundle'dan oladi va index'ni tekislaydi (ishchi fayllarga tegmaydi),
  diskda yo'q `.github\` fayllarini commit'dan tiklaydi (`.github\workflows` ga masofadan yozib bo'lmaydi).
- `backend\.env`, `backend\storage`, `.venv`, `node_modules` ga tegilmaydi.
