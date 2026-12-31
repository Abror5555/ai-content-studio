# AI Content Studio

**G'oyadan tayyor filmgacha bitta ilovada.** Mavzuni yozasiz — AI ssenariy tuzadi, har sahnaga rasm yoki video
chizadi, diktor ovozini yozadi, FFmpeg filmni o'tishlar, musiqa va subtitr bilan montaj qiladi, so'ng YouTube va
Instagram'ga joylaysiz. Multfilm, ertak, ta'limiy va qisqa (Shorts/Reels) videolar uchun.

[English README](https://github.com/Abror5555/ai-content-studio/blob/main/README.en.md) · [O'zgarishlar](https://github.com/Abror5555/ai-content-studio/blob/main/CHANGELOG.md) · [Xavfsizlik](https://github.com/Abror5555/ai-content-studio/blob/main/SECURITY.md) · MIT litsenziya

> **Holat: beta.** Demo rejim, montaj va himoya Linux hamda Windows'da avtomatik sinovdan o'tgan. Pullik AI xizmatlari bilan
> ulanish hujjatlar bo'yicha yozilgan, haqiqiy kalitlar bilan hali to'liq sinalmagan. Provayder kabinetida oylik limit qo'ying.

<p align="center">
  <img src="https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/docs/images/pipeline.svg?sanitize=true" alt="Qanday ishlaydi: g'oya → ssenariy → rasm, ovoz, video → montaj → joylash" width="100%">
</p>

## O'rnatish

Python 3.11 yoki undan yangisi kerak. Node.js va FFmpeg **kerak emas**: veb-ilova paket ichida, FFmpeg esa
`imageio-ffmpeg` bilan avtomatik keladi.

```bash
pip install ai-content-studio
ai-content-studio
```

Brauzer o'zi ochiladi (`http://127.0.0.1:8000`). Kalitsiz ham hammasi **demo rejimda** ishlaydi: ssenariy,
sahnalar, ovoz va montaj namunaviy natija bilan sinab ko'riladi, pul sarflanmaydi. Haqiqiy natija uchun
sozlash ustasida yoki **Sozlamalar** sahifasida API kalitlarini kiriting.

| Buyruq | Vazifa |
|---|---|
| `ai-content-studio --port 8766` | Boshqa port |
| `ai-content-studio --no-browser` | Brauzerni ochmaslik |
| `ai-content-studio --data-dir D:\studio` | Ma'lumotlarni boshqa papkada saqlash |
| `ai-content-studio --host 0.0.0.0` | Telefon/boshqa kompyuterdan ulanish (faqat `APP_ACCESS_TOKEN` bilan) |
| `ai-content-studio --import-v02 ...\backend\storage` | v0.2 ma'lumotlarini ko'chirish |

**Ma'lumotlar qayerda:** fayllar, loyihalar, kalitlar (`secrets.json`) va `.env` ishga tushirilgan papkada emas,
foydalanuvchi papkasida saqlanadi:
Windows — `%LOCALAPPDATA%\ai-content-studio`, macOS — `~/Library/Application Support/ai-content-studio`,
Linux — `~/.local/share/ai-content-studio`. `ACS_DATA_DIR` yoki `--data-dir` bilan o'zgartiriladi.

## Ko'rinishi

Quyidagi rasmlar ilovaning o'zidan, **demo rejimda** olingan (kalitsiz: rasm va videolar namunaviy rangli fon).

| | |
|---|---|
| ![Bosh sahifa](https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/docs/video/screenshots/01-bosh-sahifa.png) | ![Mavzu kiritish](https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/docs/video/screenshots/02-studiya-mavzu.png) |
| Bosh sahifa: loyihalar, fayllar, xizmatlar, vazifalar | Studiya: mavzu, ssenariy modeli, format, til |
| ![Qahramonlar va sahnalar](https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/docs/video/screenshots/03-qahramonlar-sahnalar.png) | ![Narx tasdig'i](https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/docs/video/screenshots/04-narx-tasdigi.png) |
| Qahramon namunasi va sahnalar | Pullik ishdan oldin narx taxmini va tasdiq |
| ![Tayyor film](https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/docs/video/screenshots/05-tayyor-film.png) | ![Modellar](https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/docs/video/screenshots/07-modellar.png) |
| Tayyor film (subtitr videoga yozilgan) | Sozlamalar → Modellar: model, yopilish sanasi, narx |

Telefon ko'rinishi va boshqa sahifalar: [docs/video/screenshots](https://github.com/Abror5555/ai-content-studio/tree/main/docs/video/screenshots).

## Imkoniyatlar

- **Studiya:** mavzu → ssenariy (Claude, ChatGPT yoki Gemini) → sahnalar (diktor matni, rasm va video promptlari,
  o'tish, ekrandagi yozuv) → har sahnani alohida qayta yaratish yoki o'z faylingizni yuklash → film.
- **Qahramonlar bir xilligi:** har qahramonga namuna rasm (ilova chizadi yoki o'zingiz yuklaysiz); sahna rasmi
  chizilganda shu sahnadagi qahramonlar namunasi modelga beriladi.
- **Rasmdan video:** sahna rasmi videoning birinchi kadri bo'ladi (Gemini Omni, Seedance).
- **Narx nazorati:** har pullik ishdan oldin taxminiy narx va tasdiq oynasi; ish oxirida qancha sarflangani.
  Tayyor qismlar qayta to'lanmaydi.
- **Uzilishdan keyin davom etish:** vazifalar SQLite'da. Server o'chib qolsa, ish to'xtagan sahnadan davom etadi,
  tayyor qadamlar va yuborilgan video so'rovlari qayta to'lanmaydi.
- **Montaj:** o'tishlar (fade, dissolve, slide, wipe), fon musiqasi (film oxirigacha takrorlanadi), subtitrni videoga
  yozish. O'zbek (oʻ, gʻ), kirill, arab va xitoy yozuvlari uchun shriftlar paket ichida. 20 daqiqalik film ham
  doimiy xotira bilan yig'iladi (o'lchov: 150 klip, 727 MB, `docs/PROGRESS.md`).
- **Modellar bir joyda:** har ish uchun model Sozlamalar → Modellar bo'limida tanlanadi. Yopilgan model tanlanmaydi,
  yopilish sanasi yaqinlashgani belgilanadi; yopilgan modelga so'rov ketmaydi, aniq xabar chiqadi.
- **Joylash:** YouTube (Shorts va uzun video), Instagram Reels; sarlavha, tavsif va teglarni AI yozadi.
- **Tillar:** interfeys o'zbek, rus, ingliz tilida; kontent (ssenariy, ovoz, subtitr) — tanlangan tilda.
- **Android ilova (APK)** — o'sha veb-ilova, kompyuterdagi backend'ga ulanadi.

## API kalitlari

Kerakli bo'lmaganini bo'sh qoldirsangiz, o'sha xizmat demo rejimda ishlaydi. Kalitlar faqat backend'da saqlanadi va
brauzerga qaytarilmaydi.

| Kalit | Qayerdan | Nima uchun |
|---|---|---|
| `ANTHROPIC_API_KEY` | [console.anthropic.com](https://console.anthropic.com/) → API Keys | Claude: ssenariy, prompt, sarlavha va tavsif |
| `OPENAI_API_KEY` | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) | ChatGPT ssenariy, GPT-Image rasm |
| `GEMINI_API_KEY` | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) | Gemini ssenariy, rasm, diktor ovozi, Omni video |
| `BYTEPLUS_API_KEY` | [console.byteplus.com](https://console.byteplus.com/) → ModelArk → API Key | Seedance video |
| `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET` | [Google Cloud Console](https://console.cloud.google.com/) → YouTube Data API v3 → OAuth client ID (Web). Redirect URI: `http://localhost:8000/api/youtube/callback` (boshqa port bo'lsa — o'sha port) | YouTube'ga yuklash |
| `INSTAGRAM_ACCESS_TOKEN`, `INSTAGRAM_USER_ID` | [developers.facebook.com](https://developers.facebook.com/) → Instagram Graph API | Instagram'ga joylash |

Qaysi model ishlatilishi va uning narxi ilovaning **Sozlamalar → Modellar** bo'limida ko'rinadi (ro'yxat rasmiy
hujjatlar bilan tekshirilgan sana ham shu yerda).

## Cheklovlar

- **Video eng qimmat qism.** Avval "Rasmlar" rejimida (rasm + sekin kamera harakati) tayyorlab, keyin faqat muhim
  sahnalarni videoga aylantirish tejamli. Narx oynasi har safar taxminiy summani ko'rsatadi.
- **Taxmin — taxmin:** reestrdagi narxlar va o'rtacha uzunliklar bo'yicha hisoblanadi; aniq summa provayder
  kabinetida. Har xizmat kabinetida oylik limit qo'yib qo'yish tavsiya etiladi.
- **YouTube:** Google tekshiruvidan o'tmagan ilova yuklagan videolar **private** bo'lib qoladi, kunlik kvota
  taxminan 6 ta video. Shorts uchun video tik (9:16) va 3 daqiqagacha.
- **Instagram:** faqat Business/Creator hisob va bog'langan Facebook sahifa bilan. Instagram faylni ochiq **https**
  manzildan oladi, shuning uchun `.env` da `PUBLIC_BASE_URL` (masalan tunnel manzili) kerak.
- **Subtitr shriftlari:** lotin, kirill, arab, xitoy (va yapon kana) paket ichida; koreys va hind yozuvlari tizim
  shriftlariga bog'liq.

## Telefon va tarmoq

1. Ma'lumotlar papkasidagi `.env` ga uzun tasodifiy `APP_ACCESS_TOKEN=...` yozing (tokensiz server tarmoqqa ochilmaydi).
2. `ai-content-studio --host 0.0.0.0` — brauzer token bilan ochiladi va uni eslab qoladi.
3. Telefonda APK ni oching: Sozlamalar → backend manzili `http://<kompyuter IP>:8000` va o'sha token.

Tayyor APK 0.3.0 ga kirmagan: uni `web/android` dan o'zingiz yig'asiz (docs/RELEASE.md). Uydan tashqarida ishlatish uchun backend'ni VPS yoki tunnel orqali chiqaring;
token majburiy. Batafsil: [SECURITY.md](https://github.com/Abror5555/ai-content-studio/blob/main/SECURITY.md).

## v0.2 dan o'tish

v0.2 `backend/` papkasidan ishga tushirilardi; v0.3 — o'rnatiladigan paket. Eski fayllar, loyihalar va kalitlarni
ko'chirish (asl fayllar o'chmaydi, mavjudlari ustiga yozilmaydi):

```bat
pip install ai-content-studio
ai-content-studio --import-v02 C:\my_project\...\ai-content-studio\backend\storage
```

`backend\.env` yonida bo'lsa, u ham ko'chiriladi. Eski `.env` dagi model nomlari (masalan `gpt-5`, `gpt-image-1`)
yopilgan bo'lsa, ilova ularni e'tiborsiz qoldirib, Sozlamalar → Modellar dagi standartdan foydalanadi.

## Manba koddan ishlab chiqish

```bash
git clone https://github.com/Abror5555/ai-content-studio.git
cd ai-content-studio
python -m venv .venv && .venv\Scripts\activate      # Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
pytest -q                                            # kalitsiz va pulsiz
cd web && npm ci && npx next build && cd ..          # veb (web/out)
ai-content-studio                                    # veb repo'dagi web/out dan beriladi
```

Windows'da tayyor skriptlar: `scripts\setup-windows.bat`, `scripts\start-backend.bat` (`--reload` bilan), veb uchun
`cd web && npm run dev`. Paket: `ACS_REQUIRE_WEB=1 python -m build`, toza sinov: `python scripts/smoke.py`.
Arxitektura: [docs/ARCHITECTURE.md](https://github.com/Abror5555/ai-content-studio/blob/main/docs/ARCHITECTURE.md), holat: [docs/PROGRESS.md](https://github.com/Abror5555/ai-content-studio/blob/main/docs/PROGRESS.md),
reliz: [docs/RELEASE.md](https://github.com/Abror5555/ai-content-studio/blob/main/docs/RELEASE.md). API hujjati server ishlaganda: `http://127.0.0.1:8000/docs`.

## Litsenziya

MIT — [LICENSE](https://github.com/Abror5555/ai-content-studio/blob/main/LICENSE). Subtitr shriftlari (Noto Sans) — SIL Open Font License 1.1
([src/ai_content_studio/fonts/OFL.txt](https://github.com/Abror5555/ai-content-studio/blob/main/src/ai_content_studio/fonts/OFL.txt)). Yaratilgan kontent va API'lardan
foydalanish har bir provayderning shartlariga bo'ysunadi.
