<p align="center">
  <img src="docs/images/banner.svg" alt="AI Content Studio" width="100%">
</p>

# AI Content Studio

**G'oyadan tayyor filmgacha bitta studiyada.** Bolalar uchun uzun multfilmlar va kattalar uchun filmlar: AI ssenariy yozadi, har bir sahnani chizadi yoki video qiladi, diktor ovozini yozadi, FFmpeg filmni montaj qiladi, tayyor videoni YouTube va Instagram'ga joylaysiz.

- **Platformalar:** kompyuter uchun veb-ilova va Android ilova (APK).
- **Ilova tili:** o'zbekcha (asosiy), ruscha, inglizcha.
- **Kontent tili:** ssenariy, diktor ovozi va subtitrlar istalgan tilda (15 ta til, ro'yxatni kengaytirish oson).
- **Versiya 0.2:** professional studiya dizayni, birinchi ochilishda sozlash ustasi, kalitsiz demo rejim, ssenariy uchun Claude / ChatGPT / Gemini tanlovi, "To'liq tayyorlash" tugmasi, Seedance 2.5 (BytePlus).

<p align="center">
  <img src="docs/images/pipeline.svg" alt="Qanday ishlaydi" width="100%">
</p>

## Studiya: g'oyadan filmgacha

1. **G'oya.** Mavzuni yozasiz, formatni (uzun 16:9 yoki Shorts 9:16), davomiylikni (30 soniyadan 20 daqiqagacha), auditoriyani (bolalar / oila / kattalar), janr, vizual uslub va kontent tilini tanlaysiz.
2. **Ssenariy modeli.** Ssenariyni **Claude**, **ChatGPT** yoki **Gemini** yozadi, qaysi biri ekanini o'zingiz tanlaysiz. Model film nomini, qisqa mazmunini, qahramonlar ro'yxatini (har sahnada bir xil ko'rinishi uchun), uslub qo'llanmasini va sahnalarni yozadi: har sahna uchun diktor matni, ekrandagi yozuv, rasm va video promptlari, davomiylik va o'tish turi.
3. **Tahrir.** Har bir sahnani o'zgartirasiz, qo'shasiz yoki o'chirasiz. Har sahnada alohida "Rasm", "Ovoz", "Video" tugmalari bor, xohlasangiz o'z rasmingiz, videongiz yoki ovozingizni yuklaysiz.
4. **To'liq tayyorlash.** Ikki yo'l bor:
   - **Avtomatik:** AI har bir sahna uchun rasm (Gemini yoki OpenAI gpt-image-1) yoki video klip (Veo, Seedance 2.5 Flash, Seedance 2.5) yaratadi, diktor ovozini yozadi (OpenAI TTS yoki Gemini TTS), keyin filmni yig'adi. Masalan: Gemini rasm + OpenAI ovoz yoki aksincha.
   - **Qo'lda:** AI faqat ssenariy yozadi, rasm/video va ovozni o'zingiz yuklaysiz, ilova montaj qiladi.
5. **Montaj.** FFmpeg sahnalarni ketma-ket yig'adi: rasmlarda sekin "Ken Burns" harakati, o'tishlar, har sahnaning ovozi, fon musiqasi (ovoz balandligi sozlanadi) va subtitrlar. Sahna ovozdan qisqa bo'lsa, ovozga moslab cho'ziladi.
6. **Joylash.** Tayyor filmni bir tugma bilan "Joylash" sahifasiga yuborasiz, sarlavha va tavsifni tanlangan model yozadi.

## Demo rejim va sozlash ustasi

- Ilova birinchi marta ochilganda **sozlash ustasi** chiqadi: ilova tili, kontent tili, AI kalitlari va (ixtiyoriy) YouTube / Instagram kalitlari so'raladi. "Demo rejimda davom etish" tugmasi bilan kalitsiz ham kirish mumkin.
- **Demo rejim:** kaliti yo'q xizmat o'rniga namunaviy natija qaytadi (namuna ssenariy, rang-barang kadrlar, sokin ovoz, qisqa demo klip). Hech qanday xato chiqmaydi va pul sarflanmaydi, butun jarayonni (ssenariy → sahnalar → montaj) sinab ko'rasiz. Demo natijalar "Demo" belgisi bilan ko'rsatiladi.
- **Kalitlar xavfsizligi:** sozlash ustasi yoki Sozlamalarda kiritilgan kalitlar faqat backend'dagi `storage/secrets.json` fayliga yoziladi (fayl huquqi 600), brauzerga hech qachon qaytarilmaydi, faqat oxirgi 4 belgisi ko'rinadi. Kalitlarni faqat backend ishlayotgan kompyuterning o'zidan o'zgartirish mumkin (yoki `APP_ACCESS_TOKEN` o'rnatilganda). `.env` dagi kalitlar ham ishlaydi, Sozlamalarda kiritilgani ustun turadi.

## Imkoniyatlar

| Bo'lim | Nima qiladi | Qaysi xizmat |
|---|---|---|
| **Bosh sahifa** | So'nggi loyihalar, ulangan xizmatlar, vazifalar, demo rejim ogohlantirishi | — |
| **Studiya** | Ssenariy, sahnalar, sahna bo'yicha rasm/ovoz/video, "To'liq tayyorlash" (avtomatik yoki qo'lda), tayyor film | Claude / ChatGPT / Gemini, Gemini / OpenAI rasm, OpenAI / Gemini TTS, Veo / Seedance, FFmpeg |
| **Rasmlar** | Matndan rasm (1:1, 9:16, 16:9), promptni tanlangan model bilan boyitish | Gemini yoki OpenAI (gpt-image-1) |
| **Videolar** | Matndan video klip: Veo 4–8 soniya, Seedance 4–30 soniya, sifat tanlovi | Google Veo, Seedance 2.5 / 2.5 Flash (BytePlus) |
| **Montaj** | Klip va rasmlarni qo'lda yig'ish: o'tishlar, musiqa, subtitr, Shorts / uzun / kvadrat | FFmpeg |
| **Joylash** | YouTube (Shorts yoki oddiy video), Instagram (rasm yoki Reels); sarlavha va tavsifni AI yozadi | YouTube Data API v3, Instagram Graph API |
| **Kutubxona** | Barcha fayllar, ko'rish, o'chirish, montajga yoki joylashga yuborish | — |
| **Sozlamalar** | API kalitlari, ilova va kontent tili, backend manzili, sozlash ustasini qayta ochish | — |

> Claude rasm yoki video chizmaydi: u ssenariy, promptlar, sarlavha va tavsif yozadi. Rasmni Gemini yoki OpenAI, videoni Veo yoki Seedance, ovozni OpenAI yoki Gemini TTS yaratadi.

## Seedance 2.5 (BytePlus ModelArk)

Seedance ilovaga **rasmiy BytePlus ModelArk API** orqali ulangan (ByteDance'ning xalqaro bulut platformasi). Ikki model bor:

| Model | Model ID | Sifat | Narx (BytePlus rasmiy sahifasi, 2026-12) |
|---|---|---|---|
| Seedance 2.5 Flash | `dreamina-seedance-2-5-flash-261115` | 480p, 720p | 480p ≈ $0.07/s, 720p ≈ $0.15/s |
| Seedance 2.5 | `dreamina-seedance-2-5-260628` | 480p, 720p, 1080p | 480p ≈ $0.10/s, 720p ≈ $0.23/s, 1080p ≈ $0.57/s |

- Narx token bo'yicha olinadi (2.5: 1 mln token uchun $10.70, 1080p uchun $11.70; 2.5 Flash: $7.00), jadvaldagi soniya narxlari BytePlus'ning o'z hisob-kitobi. Masalan, 3 daqiqalik filmni Seedance 2.5 Flash 720p bilan to'liq video qilish taxminan **$27** turadi. Bepul limit ko'rsatilmagan, to'lov ishlatilganiga qarab olinadi.
- **Hudud:** API manzili `https://ark.ap-southeast.bytepluses.com/api/v3` (Janubi-Sharqiy Osiyo). Xizmat va modellarning ochiqligi mamlakat va hisobga bog'liq, ro'yxatdan o'tishda BytePlus konsolida tekshiring.
- Kalit: [console.byteplus.com](https://console.byteplus.com/) → ModelArk → API Key. `BYTEPLUS_API_KEY` sifatida `.env` ga yoki ilova Sozlamalariga yoziladi.
- BytePlus tayyor videoning havolasini vaqtincha beradi, ilova uni darhol yuklab olib kutubxonaga saqlaydi.
- **Eslatma:** `seedance.ai` sayti rasmiy emas (ByteDance bilan bog'liq bo'lmagan mustaqil sayt, API'si yo'q). Ilova u bilan ishlamaydi.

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
 │  UI: uz / ru / en    │        │  • Claude, OpenAI, Gemini, Veo, Seedance │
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
│   │   ├── routers/    API yo'llari (core, setup, studio, create, montage, publish)
│   │   ├── services/   llm (Claude/ChatGPT/Gemini), script, images, tts, video_providers,
│   │   │               seedance, gemini (Veo), demo, montage, youtube, instagram
│   │   ├── projects.py Studiya loyihalari (storage/projects/*.json)
│   │   ├── config.py   .env va storage/secrets.json sozlamalari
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

Bu skript Python muhitini yaratadi, paketlarni o'rnatadi va `backend\.env` faylini namunadan nusxalaydi. Kalitlarni ilova ochilganda chiqadigan sozlash ustasida kiritish eng qulay yo'l (yoki `backend\.env` ga yozing).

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

Kalitlarni ilovaning sozlash ustasi yoki Sozlamalar sahifasida kiritasiz (yoki `backend\.env` fayliga yozasiz). Kerakli bo'lmaganini bo'sh qoldirsangiz, o'sha xizmat demo rejimda ishlaydi, qolganlari haqiqiy natija beradi. Bitta matn kaliti (Claude, OpenAI yoki Gemini) bo'lsa, ssenariy haqiqiy bo'ladi.

| Kalit | Qayerdan | Nima uchun |
|---|---|---|
| `ANTHROPIC_API_KEY` | [console.anthropic.com](https://console.anthropic.com/) → API Keys | Claude: ssenariy, prompt, sarlavha va tavsif |
| `OPENAI_API_KEY` | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) | ChatGPT ssenariy, gpt-image-1 rasm, diktor ovozi (TTS) |
| `GEMINI_API_KEY` | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) | Gemini ssenariy, rasm, ovoz va Veo video |
| `BYTEPLUS_API_KEY` | [console.byteplus.com](https://console.byteplus.com/) → ModelArk → API Key | Seedance 2.5 va 2.5 Flash video |
| `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET` | [Google Cloud Console](https://console.cloud.google.com/) → YouTube Data API v3 ni yoqing → OAuth consent screen → Credentials → OAuth client ID (Web application). Redirect URI: `http://localhost:8000/api/youtube/callback` | YouTube'ga yuklash |
| `INSTAGRAM_ACCESS_TOKEN`, `INSTAGRAM_USER_ID` | [developers.facebook.com](https://developers.facebook.com/) → ilova yarating → Instagram Graph API → uzoq muddatli token va Instagram Business hisob ID | Instagram'ga joylash |

Kalitlarni hech qachon git'ga qo'shmang: `.env` fayli `.gitignore` da turibdi.

## Cheklovlar (oldindan bilib qo'ying)

- **Video eng qimmat qism.** Seedance va Veo har soniya uchun haq oladi. Uzun film uchun avval "Rasmlar" rejimida (rasm + harakat) tayyorlab, keyin faqat muhim sahnalarni videoga aylantirish tejamli.
- **Veo pullik.** Google Veo video yaratish Gemini API'da pulli tarif (billing) yoqilganda ishlaydi va har soniya video uchun haq olinadi. Avval 1–2 ta qisqa klip bilan sinab ko'ring.
- **YouTube:** Google tekshiruvidan (audit) o'tmagan ilova yuklagan videolar **private** holatda qoladi va kunlik kvota taxminan **6 ta video** ga yetadi. Videoni YouTube Studio'da qo'lda "Public" qilasiz yoki ilovani Google auditiga topshirasiz. Shorts uchun video tik (9:16) va 3 daqiqagacha bo'lishi kerak.
- **Instagram:** faqat **Business yoki Creator** hisob va unga bog'langan **Facebook sahifa** bilan ishlaydi. Instagram faylni internetdagi ochiq **https** manzildan oladi, shuning uchun `.env` da `PUBLIC_BASE_URL` (masalan tunnel manzili) bo'lishi shart.
- **Fon vazifalari xotirada saqlanadi:** backend qayta ishga tushsa, davom etayotgan vazifalar ro'yxati tozalanadi (fayllar o'chmaydi).
- **Narxlar:** Claude, OpenAI va Gemini so'rovlari ham pullik. Har bir xizmat kabinetida limit qo'yib qo'yishni maslahat beraman.

## Ilova tillari va kontent tillari

- Interfeys matnlari: `web/src/i18n/uz.ts`, `ru.ts`, `en.ts`. Yangi til qo'shish uchun shu fayllardan birini nusxalab, tarjima qiling va `web/src/lib/i18n.tsx` ga ulang.
- Kontent tillari ro'yxati: `backend/app/languages.py`. Tanlangan model ssenariy, ovoz matni, subtitr, sarlavha va tavsifni shu tilda yozadi; rasm va video promptlari esa sifat uchun inglizcha yoziladi.

## API qisqacha

| Yo'l | Vazifa |
|---|---|
| `GET /api/health`, `/api/providers`, `/api/languages` | Holat, ulangan xizmatlar, kontent tillari |
| `GET /api/setup/status`, `POST /api/setup/keys` | Sozlash ustasi: kalitlar holati (qiymatsiz), kalitlarni saqlash |
| `POST /api/studio/script` | Ssenariy yozish (Claude / ChatGPT / Gemini) va loyiha yaratish |
| `GET/PUT/DELETE /api/studio/projects/{id}` | Loyihani ko'rish, tahrirlash, o'chirish |
| `POST /api/studio/projects/{id}/scenes/{sid}/image\|voice\|video` | Bitta sahna uchun rasm, ovoz yoki video |
| `POST /api/studio/projects/{id}/produce` | To'liq tayyorlash (avtomatik yoki qo'lda) va montaj |
| `POST /api/prompts/enhance` | Promptni tanlangan model bilan yaxshilash |
| `POST /api/images/generate` | Rasm yaratish (Gemini / OpenAI) |
| `GET /api/video-providers`, `POST /api/videos/generate` | Video modellar ro'yxati; Veo yoki Seedance klip |
| `GET /api/tts/voices` | Diktor ovozlari |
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

Testlar kalitlarsiz ishlaydi va pul sarflamaydi: backend holati, til ro'yxati, FFmpeg montaji, kalitlar brauzerga qaytmasligi, Seedance so'rovining tuzilishi va demo rejimda to'liq studiya jarayoni (ssenariy → sahnalar → avtomatik tayyorlash → film) tekshiriladi.

## Keyingi qadamlar

- [ ] Haqiqiy kalitlar bilan Claude, ChatGPT, Gemini, Veo va Seedance'ni sinash
- [ ] Seedance'da rasmdan video (sahna kadrini birinchi kadr sifatida berish)
- [ ] Qahramonlar uchun bir xil ko'rinish (reference rasm)
- [ ] Vazifalarni bazada saqlash (backend qayta ishga tushganda yo'qolmasligi uchun)
- [ ] Imzolangan release APK
