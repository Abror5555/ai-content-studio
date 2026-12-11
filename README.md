<p align="center">
  <img src="docs/images/banner.svg" alt="AI Content Studio" width="100%">
</p>

# AI Content Studio

**G'oyadan YouTube va Instagram'gacha bitta ilovada.** Rasm yaratish, Gemini Veo bilan qisqa videolar, Claude yordamida ssenariy va sahna rejasi, FFmpeg montaj (qisqa kliplardan uzun video) va tayyor videoni YouTube (Shorts + uzun video) hamda Instagram'ga joylash.

- **Platformalar:** kompyuter uchun veb-ilova va Android ilova (APK).
- **Ilova tili:** o'zbekcha (asosiy), ruscha, inglizcha. Til tugmasi har sahifada bor.
- **Kontent tili:** yaratiladigan matn, ovoz va subtitrlar istalgan tilda bo'ladi. Reja, video, rasm va joylash sahifalarida "Kontent tili" tanlovi bor (15 ta til, ro'yxatni kengaytirish oson).

<p align="center">
  <img src="docs/images/pipeline.svg" alt="Qanday ishlaydi" width="100%">
</p>

## Imkoniyatlar

| Bo'lim | Nima qiladi | Qaysi xizmat |
|---|---|---|
| **Rasmlar** | Matndan rasm yaratadi (1:1, 9:16, 16:9), promptni avval Claude bilan boyitish mumkin | Google Gemini yoki OpenAI (gpt-image-1) |
| **Videolar** | Matndan 4–8 soniyalik qisqa video klip | Google Veo (Gemini API) |
| **Reja (Claude)** | Mavzu bo'yicha sahnalar rejasi: har sahna uchun video prompt, ovoz matni, ekrandagi yozuv, o'tish turi, sarlavha, tavsif va teglar. Bitta tugma bilan barcha sahnalarni Veo'da yaratib, avtomatik montaj qiladi | Claude + Veo + FFmpeg |
| **Montaj** | Kliplar va rasmlarni ketma-ket yig'adi: o'tishlar (fade, dissolve, slide...), fon musiqasi, subtitrlar, Shorts (1080×1920), uzun video (1920×1080) yoki kvadrat format | FFmpeg |
| **Joylash** | YouTube'ga yuklash (Shorts yoki oddiy video), Instagram'ga rasm yoki Reels; sarlavha va tavsifni Claude kontent tilida yozib beradi | YouTube Data API v3, Instagram Graph API |
| **Kutubxona** | Barcha yaratilgan va yuklangan fayllar, ko'rish, o'chirish, montajga yoki joylashga yuborish | — |
| **Sozlamalar** | Backend manzili, kirish tokeni, ilova tili, standart kontent tili | — |

> Claude o'zi rasm yoki video **chizmaydi**. Ilovada u rejalashtiruvchi: ssenariy yozadi, promptlarni yaxshilaydi, sarlavha va tavsif tayyorlaydi. Rasmni Gemini yoki OpenAI, videoni Veo chizadi.

## Ko'rinishi

<p align="center">
  <img src="docs/images/ui-desktop.svg" alt="Veb-ilova" width="100%">
</p>
<p align="center">
  <img src="docs/images/ui-mobile.svg" alt="Android ilova" width="100%">
</p>

<sub>Rasmlar interfeys tuzilishini ko'rsatuvchi chizmalar (SVG), haqiqiy ekran suratlari emas.</sub>

## Arxitektura

```
 ┌──────────────────────┐        ┌─────────────────────────────────────────┐
 │  Veb (Next.js)       │  HTTP  │  Backend (FastAPI, Python)              │
 │  Android (Capacitor) │ ─────► │  • API kalitlari faqat shu yerda (.env)  │
 │  UI: uz / ru / en    │        │  • Claude, OpenAI, Gemini, Veo          │
 └──────────────────────┘        │  • FFmpeg montaj, fon vazifalari (jobs) │
                                 │  • YouTube OAuth, Instagram Graph API   │
                                 │  • storage/ — rasm, video, musiqa        │
                                 └─────────────────────────────────────────┘
```

- **Kalitlar xavfsizligi:** hech bir API kalit veb yoki Android ilovaga tushmaydi. Ilova faqat sizning backend'ingizga murojaat qiladi. Backend'ni internetga ochsangiz, `.env` dagi `APP_ACCESS_TOKEN` ni to'ldiring va shu tokenni ilova Sozlamalariga yozing.
- **Uzoq vazifalar** (video yaratish, montaj, yuklash) fonda ishlaydi, ilova esa jarayon foizini ko'rsatib turadi.

### Papkalar

```
ai-content-studio/
├── backend/            FastAPI server
│   ├── app/
│   │   ├── routers/    API yo'llari (core, create, montage, publish)
│   │   ├── services/   claude, gemini (rasm + Veo), openai_images, montage, youtube, instagram
│   │   ├── config.py   .env sozlamalari
│   │   ├── jobs.py     fon vazifalari
│   │   └── storage.py  fayllar ombori
│   ├── tests/          pytest testlari
│   └── .env.example    kalitlar namunasi
├── web/                Next.js veb + Capacitor Android
│   ├── src/app/        sahifalar
│   ├── src/i18n/       uz.ts, ru.ts, en.ts
│   └── android/        Android Studio loyihasi
├── scripts/            Windows uchun tez ishga tushirish fayllari
└── docs/images/        README rasmlari
```

## O'rnatish (Windows)

### 1. Kerakli dasturlar

- [Python 3.11+](https://www.python.org/downloads/) (o'rnatishda "Add python.exe to PATH" belgisini qo'ying)
- [Node.js 20+](https://nodejs.org/) (LTS)
- [Git](https://git-scm.com/download/win)
- **FFmpeg:** terminalda `winget install Gyan.FFmpeg` buyrug'ini bering, keyin terminalni yopib qayta oching va `ffmpeg -version` bilan tekshiring.
- APK uchun: [Android Studio](https://developer.android.com/studio)

### 2. Loyihani yuklab olish

```bat
cd C:\my_project\mantajor
git clone https://github.com/Abror5555/ai-content-studio.git
cd ai-content-studio
```

### 3. Tez yo'l: tayyor skriptlar

```bat
scripts\setup-windows.bat
```

Bu skript Python muhitini yaratadi, paketlarni o'rnatadi va `backend\.env` faylini namunadan nusxalaydi. Keyin `backend\.env` ni oching va kalitlarni yozing (pastda qaysi kalit qayerdan olinishi yozilgan).

Ikki alohida terminal oynasida:

```bat
scripts\start-backend.bat
```
```bat
scripts\start-web.bat
```

- Veb-ilova: http://localhost:3000
- Backend API hujjati: http://localhost:8000/docs

### 3a. Qo'lda o'rnatish (xohlasangiz)

```bat
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

Ikkinchi terminalda:

```bat
cd web
npm install
npm run dev
```

## Android ilova (APK)

1. Telefon va kompyuter bitta Wi-Fi tarmog'ida bo'lsin. Kompyuter IP manzilini `ipconfig` bilan bilib oling (masalan `192.168.1.10`).
2. Backend'ni tarmoq uchun oching: `uvicorn app.main:app --host 0.0.0.0 --port 8000`. Windows Firewall so'rasa, ruxsat bering.
3. APK yig'ish:

```bat
cd web
npm run build
npx cap sync android
npx cap open android
```

4. Android Studio ochiladi: **Build → Build App Bundle(s) / APK(s) → Build APK(s)**. Tayyor fayl: `web\android\app\build\outputs\apk\debug\app-debug.apk`.
5. Ilovani telefonda oching, **Sozlamalar** sahifasida backend manzilini `http://192.168.1.10:8000` deb yozing.

> Ilova uydan tashqarida ham ishlashi uchun backend'ni serverga (VPS) yoki tunnelga (masalan Cloudflare Tunnel) chiqarish kerak. Unda `APP_ACCESS_TOKEN` ni albatta qo'ying.

## API kalitlari: qayerdan olinadi

Hammasi `backend\.env` fayliga yoziladi. Kerakli bo'lmaganini bo'sh qoldirsangiz, ilova o'sha xizmatni "Sozlanmagan" deb ko'rsatadi, qolganlari ishlayveradi.

| Kalit | Qayerdan | Nima uchun |
|---|---|---|
| `ANTHROPIC_API_KEY` | [console.anthropic.com](https://console.anthropic.com/) → API Keys | Reja, prompt yaxshilash, sarlavha va tavsif |
| `GEMINI_API_KEY` | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) | Gemini rasm va Veo video |
| `OPENAI_API_KEY` | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) | OpenAI rasm (ixtiyoriy) |
| `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET` | [Google Cloud Console](https://console.cloud.google.com/) → YouTube Data API v3 ni yoqing → OAuth consent screen → Credentials → OAuth client ID (Web application). Redirect URI: `http://localhost:8000/api/youtube/callback` | YouTube'ga yuklash |
| `INSTAGRAM_ACCESS_TOKEN`, `INSTAGRAM_USER_ID` | [developers.facebook.com](https://developers.facebook.com/) → ilova yarating → Instagram Graph API → uzoq muddatli token va Instagram Business hisob ID | Instagram'ga joylash |

Kalitlarni hech qachon git'ga qo'shmang: `.env` fayli `.gitignore` da turibdi.

## Cheklovlar (oldindan bilib qo'ying)

- **Veo pullik.** Google Veo video yaratish Gemini API'da pulli tarif (billing) yoqilganda ishlaydi va har soniya video uchun haq olinadi. Avval 1–2 ta qisqa klip bilan sinab ko'ring.
- **YouTube:** Google tekshiruvidan (audit) o'tmagan ilova yuklagan videolar **private** holatda qoladi va kunlik kvota taxminan **6 ta video** ga yetadi. Videoni YouTube Studio'da qo'lda "Public" qilasiz yoki ilovani Google auditiga topshirasiz. Shorts uchun video tik (9:16) va 3 daqiqagacha bo'lishi kerak.
- **Instagram:** faqat **Business yoki Creator** hisob va unga bog'langan **Facebook sahifa** bilan ishlaydi. Instagram faylni internetdagi ochiq **https** manzildan oladi, shuning uchun `.env` da `PUBLIC_BASE_URL` (masalan tunnel manzili) bo'lishi shart.
- **Fon vazifalari xotirada saqlanadi:** backend qayta ishga tushsa, davom etayotgan vazifalar ro'yxati tozalanadi (fayllar o'chmaydi).
- **Narxlar:** Claude, OpenAI va Gemini so'rovlari ham pullik. Har bir xizmat kabinetida limit qo'yib qo'yishni maslahat beraman.

## Ilova tillari va kontent tillari

- Interfeys matnlari: `web/src/i18n/uz.ts`, `ru.ts`, `en.ts`. Yangi til qo'shish uchun shu fayllardan birini nusxalab, tarjima qiling va `web/src/lib/i18n.tsx` ga ulang.
- Kontent tillari ro'yxati: `backend/app/languages.py`. Claude ssenariy, ovoz matni, subtitr, sarlavha va tavsifni shu tanlangan tilda yozadi; Veo uchun video promptlar esa sifat uchun inglizcha yoziladi.

## API qisqacha

| Yo'l | Vazifa |
|---|---|
| `GET /api/health`, `/api/providers`, `/api/languages` | Holat, ulangan xizmatlar, kontent tillari |
| `POST /api/prompts/enhance` | Promptni Claude bilan yaxshilash |
| `POST /api/images/generate` | Rasm yaratish (Gemini / OpenAI) |
| `POST /api/videos/generate` | Veo video klip |
| `POST /api/plans`, `/api/plans/generate` | Claude rejasi; reja bo'yicha kliplar + avto montaj |
| `POST /api/metadata` | Sarlavha, tavsif, teglar |
| `POST /api/montage/render` | Montaj |
| `GET /api/assets`, `POST /api/assets/upload` | Kutubxona |
| `GET /api/jobs/{id}` | Fon vazifasi holati |
| `/api/youtube/*`, `/api/instagram/*` | Joylash |

To'liq hujjat backend ishlab turganda: http://localhost:8000/docs

## Testlar

```bat
cd backend
.venv\Scripts\activate
pip install -r requirements-dev.txt
pytest
```

Testlar kalitlarsiz ishlaydi: backend holati, til ro'yxati va FFmpeg montaji (Shorts formati) tekshiriladi.

## Keyingi qadamlar

- [ ] Haqiqiy kalitlar bilan Gemini, Veo, OpenAI va Claude'ni sinash
- [ ] Ovoz (TTS) qo'shish: sahna ovoz matnini kontent tilida o'qitish
- [ ] Vazifalarni bazada saqlash (backend qayta ishga tushganda yo'qolmasligi uchun)
- [ ] Imzolangan release APK
