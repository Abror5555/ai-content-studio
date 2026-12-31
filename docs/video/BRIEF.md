# AI Content Studio v0.3 — video uchun qisqa ma'lumot (faqat o'lchangan raqamlar)

Hamma raqamlar 2026-12-31 da o'lchangan. Muhit: bulut konteyneri, 2 CPU, 15 GB RAM, Linux, Python 3.13,
imageio-ffmpeg 0.8.2 (FFmpeg 9.0.2). Taxmin yoki va'da yo'q; narx taxminlari alohida — `docs/REAL_KEYS_TEST.md`.

## Bir gapda

Mavzudan tayyor filmgacha (ssenariy → sahna rasmlari/videolari → diktor ovozi → montaj → YouTube/Instagram) —
`pip install ai-content-studio` va bitta `ai-content-studio` buyrug'i. Node.js va FFmpeg o'rnatish shart emas.

## O'rnatish va toza muhit

| O'lchov | Natija |
|---|---|
| Wheel hajmi | 7,16 MB (veb-ilova 64 fayl + 3 shrift ichida) |
| sdist hajmi | 7,08 MB |
| `twine check --strict` | PASSED |
| Toza venv, PATH'da Node va FFmpeg yo'q, kalitsiz | server ochildi, `/`, `/studio/`, `/settings/` → 200, FFmpeg imageio'dan topildi |
| Shu muhitda demo: mavzu → film | 23,5 s lik 1080×1920 film, subtitr yozilgan, 2,63 MB |

## Montaj (C)

Sintetik 8 s lik 1080p kliplar, hammasi fade o'tish:

| Usul | Klip | Film | Vaqt | Eng katta xotira |
|---|---|---|---|---|
| v0.2 (bitta filter_complex) | 10 | 75,5 s | 41,3 s | 2 281 MB |
| v0.2 (bitta filter_complex) | 40 | 300,5 s | 172,3 s | 8 329 MB |
| v0.3 (bo'lakli, subtitr bilan) | 10 | 75,5 s | 46,2 s | 727 MB |
| v0.3 (bo'lakli, subtitr bilan) | 150 | 1 125,5 s (18 daq 45,5 s) | 686,3 s | 727 MB |

- 150 klipli film: 33 765 kadr — kutilgan son bilan aynan bir xil; oxirgi subtitr 00:18:45,500 da = film oxiri.
  Oraliq kesh eng ko'pi 2,0 GB, natija 870 MB.
- v0.2 dagi xato: 20×8 s + 19 fade → film 150,5 s, oxirgi subtitr 160 s da. v0.3: film 150,5 s (4 515 kadr),
  audio 150,5 s, oxirgi subtitr 150,5 s.
- Diktor ovozi o'tishdan keyin boshlanadi: o'lchangan boshlanish 2,000 s (kutilgan 2,000 s, ±2 ms).
- Shriftlar: o'zbek lotin (oʻ gʻ), kirill, arab, xitoy — tizim shriftlarisiz ham "glyph not found" yo'q;
  shriftsiz nazorat sinovida arab va xitoy kvadratcha bo'lib chiqdi.

## Ishonchlilik (D)

- Jonli sinov: "to'liq tayyorlash" paytida server `kill -9` → qayta yoqildi → vazifa davom etdi (`attempts=2`),
  faqat uzilgan qadam qayta bajarildi, holat `done`.
- Veb orqali: `AUTO_RESUME=false` bilan to'xtagan vazifa banneri → "Davom ettirish" → `done`.

## Xavfsizlik (B)

Jonli uvicorn sinovi (tarmoq manzili + token): tokensiz 401, token bilan 200, `Host: evil.com` 400, begona
Origin'dan POST 403, o'z Origin'i 200. Tokensiz `--host 0.0.0.0`: tarmoqdan 503, 127.0.0.1 dan 200.

## Testlar

266 ta pytest testi, hammasi o'tdi (~99 s), kalitsiz va pulsiz:

| Bo'lim | Fayl | Testlar |
|---|---|---|
| A. Modellar | test_models.py | 24 |
| B. Xavfsizlik | test_security.py | 37 |
| C. Montaj | test_montage.py | 14 |
| D. Davom ettirish | test_resume.py | 8 |
| Yangi imkoniyatlar (qahramon, rasmdan video, narx) | test_features.py | 12 |
| Poydevor (paket, CLI, FFmpeg, ma'lumotlar papkasi) | test_foundation.py | 22 |
| Narx reestri (har model × har sifat/o'lcham) | test_prices.py | 119 |
| Reliz himoyasi (teg = versiya) | test_release.py | 12 |
| API, studiya, hujjatlar | test_api.py, test_studio.py, test_docs.py | 18 |

Tarix skaneri: 12 commit, 304 fayl versiyasi — haqiqiy kalit yoki shaxsiy ma'lumot topilmadi (`docs/PROGRESS.md`).

## Skrinshotlar (`screenshots/`, 1920×1080, o'zbekcha, demo rejim, kalit ko'rinmaydi)

| Fayl | Nima ko'rinadi |
|---|---|
| 01-bosh-sahifa.png | Bosh sahifa: loyihalar, so'nggi fayllar, ulangan xizmatlar, vazifalar |
| 02-studiya-mavzu.png | Yangi film: mavzu, ssenariy modeli, format, tomoshabin, til |
| 03-qahramonlar-sahnalar.png | Qahramon namunasi va sahnalar (diktor matni, sahnadagi qahramonlar) |
| 04-narx-tasdigi.png | Pullik ishdan oldin narx oynasi: jami, har qadam, model |
| 05-tayyor-film.png | Tayyor film, subtitr videoga yozilgan |
| 06-rasmlar.png | Rasm yaratish sahifasi |
| 07-modellar.png | Sozlamalar → Modellar: standart, yopilish sanasi, narx |
| 08-montaj.png | Qo'lda montaj sahifasi |
| 09-telefon.png | Telefon ko'rinishi (412×915 @2x) |

Demo rejimda rasm va videolar namunaviy rangli fon — haqiqiy multfilm kadrlari emas.

## Hali yo'q

- **30–40 s lik multfilm (16:9 va 9:16)** haqiqiy kalitlar bilan — pullik, faqat Sizning ruxsatingiz va
  kompyuteringizda. Qadamlar va narx taxmini: `docs/REAL_KEYS_TEST.md`. Tayyor bo'lgach shu papkaga
  `cartoon-16x9.mp4`, `cartoon-9x16.mp4` va haqiqiy sarf (`Sarflandi: $…`) qo'shiladi.
- Windows'da `ai-content-studio` va GitHub Actions hali ishga tushirilmagan (repo push qilinmagan).
