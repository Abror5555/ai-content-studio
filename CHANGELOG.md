# O'zgarishlar / Changelog

Format: [Keep a Changelog](https://keepachangelog.com/), versiyalar [SemVer](https://semver.org/).

## [0.3.0] — 2026-12-31

### Qo'shildi / Added
- **PyPI paketi:** `pip install ai-content-studio` va bitta `ai-content-studio` buyrug'i (server + brauzer). Veb-ilova
  paket ichida, FFmpeg `imageio-ffmpeg` dan — Node.js va FFmpeg o'rnatish shart emas.
- **Qahramon namunalari:** har qahramonga namuna rasm (chizish yoki yuklash), sahna rasmlarida bir xil ko'rinish.
- **Rasmdan video:** sahna rasmi videoning birinchi kadri (Gemini Omni, Seedance).
- **Narx taxmini va tasdiq** har pullik ishdan oldin; ish oxirida sarflangan summa. `COST_CONFIRM_ABOVE_USD`.
- **Model reestri:** barcha model nomlari bir joyda, Sozlamalar → Modellar bo'limida tanlanadi; yopilgan model
  tanlanmaydi va unga so'rov ketmaydi (aniq xabar).
- **Vazifalar SQLite'da:** server qayta yoqilsa ish to'xtagan joyidan davom etadi (`AUTO_RESUME`), tayyor qadamlar
  qayta to'lanmaydi; "Davom ettirish" tugmasi.
- Subtitr shriftlari paket ichida: lotin (o'zbek ʻ), kirill, arab, xitoy.
- `--import-v02` (eski ma'lumotlarni ko'chirish), `--data-dir`, `--no-browser`, `#token=` bilan brauzer ochish.
- GitHub Actions: testlar (Linux, Windows), toza muhit sinovi, PyPI'ga Trusted Publishing, imzolangan APK workflow'i (APK bu relizga kirmagan).

### O'zgardi / Changed
- **Montaj qayta yozildi:** har klip va o'tish alohida FFmpeg buyrug'ida, bo'laklar keshlanadi. 20 daqiqalik film
  doimiy xotira bilan (150 klip: 727 MB; avval 40 klipning o'zi 8,3 GB olardi). Diktor ovozi o'tishda yutilmaydi,
  musiqa film oxirigacha takrorlanadi, diktor ovozi musiqa bilan aralashganda pasaymaydi.
- Ma'lumotlar foydalanuvchi papkasida (`platformdirs`), ishga tushirilgan papkada emas.
- Standart modellar yangilandi (rasmiy hujjatlar bilan tekshirildi, `docs/ARCHITECTURE.md` §5). Asosiy diktor ovozi —
  Gemini TTS. Video: Veo o'rniga Gemini Omni (eski `veo` nomi ham qabul qilinadi).
- Loyiha tuzilmasi: `backend/app` → `src/ai_content_studio`, `backend/tests` → `tests`.

### Tuzatildi / Fixed
- O'tishlar bo'lganda subtitrlar surilib ketardi (20×8 s + 19 fade: film 150,5 s, oxirgi subtitr 160 s da edi).
- **Xavfsizlik:** YouTube callback'dagi XSS; Host sarlavhasi tekshiruvi (DNS rebinding); boshqa saytlardan POST
  (CSRF) bloklandi; tarmoqqa tokensiz ochish taqiqlandi; kalit tahriri IP bo'yicha emas (proxy orqasida hamma lokal
  ko'rinardi); `youtube_token.json` ham `0600` bilan.
- Telefon ekranida studiya, bosh sahifa va video sahifalari gorizontal toshib ketardi.
- Server tez qayta yoqilganda port "band" deb xato berardi (Linux/macOS).
- **Narx taxmini:** Gemini Omni 1.2 Flash'da faqat 720p narxi bor edi, 360p / 1080p / 4k ham $0.07/s deb
  hisoblanardi. Endi har sifat o'z narxi bilan (360p $0.0232, 720p $0.0695, 1080p $0.1043, 4k $0.2085). Reestrda
  yo'q sifat yoki o'lcham uchun boshqasining narxi jimgina olinmaydi: "narxi noma'lum" deb ko'rsatiladi va tasdiq
  so'raladi (Seedance 2.6 Flash 480p, OpenAI 1536x864 / 864x1536 rasmlari). Taxmin so'rovga aslida ketadigan sifat
  bo'yicha (model qo'llamasa "480p → 720p" deb yoziladi).
- Telefonda (390 px) ogohlantirish belgilari siqilib kichrayardi; sozlash oynasida "Boshlash" tugmasi alohida
  qatorga tushib qolardi.
- PyPI relizi: teg `__version__` ga teng bo'lmasa yoki versiya `dev` bo'lsa to'xtaydi; qo'lda ishga tushirish
  (workflow_dispatch) faqat yig'adi, yuklamaydi.
- README rasmlari va havolalari to'liq https manzilda (PyPI sahifasida ham ishlashi uchun).

### Olib tashlandi / Removed
- Yopilgan modellar standartdan olib tashlandi: `gpt-5`, `gpt-image-1`, `gemini-2.5-flash-preview-tts`,
  `veo-3.0-fast-generate-001`, `gemini-omni-1.1-flash`. OpenAI TTS (`gpt-4o-mini-tts`) 2027-01-06 dan keyin
  yashiriladi.

## [0.2.0]
- Studiya (g'oyadan filmgacha), demo rejim va sozlash ustasi, Seedance, YouTube/Instagram'ga joylash, Android ilova.
