# Haqiqiy kalitlar bilan sinov: ro'yxat va taxminiy narx

Bu sinovlar pullik. Ularni faqat Siz, o'z kompyuteringizda, kalitlarni ilovaga o'zingiz kiritib bajarasiz. Har pullik
amaldan oldin ilova narx oynasini ko'rsatadi — summa quyidagidan farq qilsa, ilovadagisi to'g'riroq (u Sizning
sozlamalaringiz bilan hisoblanadi).

Narxlar `models.py` reestridan (rasmiy narxlar, 2026-12-31 da tekshirilgan) ilovaning o'zi `dry_run` bilan
hisoblagan — tarmoqqa so'rov yuborilmagan. Diktor uzunligi 2,3 so'z/s deb olinadi; rasm modellariga beriladigan namuna
rasmlarning kirish narxi kirmagan. Aniq summa — provayder kabinetida.

## 0. Tayyorgarlik (bepul)

1. `pip install -e ".[dev]"` (yoki relizdan keyin `pip install ai-content-studio`), `ai-content-studio`.
2. Sozlamalar → kalitlar: Anthropic, OpenAI, Gemini, BytePlus (keraklilarini).
3. Har provayder kabinetida oylik limit qo'ying (masalan $10).

## 1. Har provayderni alohida tekshirish (kichik, arzon)

| # | Nima | Qayerda | Taxminiy narx | Nimani tekshirish |
|---|---|---|---|---|
| 1 | Ssenariy, Claude (36 s, bolalar) | Studiya → Ssenariy yozish | $0.08 | 4–5 sahna, `characters`, o'zbekcha diktor matni |
| 2 | Ssenariy, ChatGPT | xuddi shunday | $0.04 | JSON xatosiz keladi |
| 3 | Ssenariy, Gemini | xuddi shunday | $0.03 | JSON xatosiz keladi |
| 4 | Qahramon namunasi (Gemini rasm) | Qahramonlar → Namuna chizish | $0.03 | oq fon, to'liq bo'y |
| 5 | Sahna rasmi namuna bilan (Gemini) | sahna → Rasm | $0.03 | qahramon namunadagidek |
| 6 | Bitta rasm (OpenAI) | Rasmlar | $0.04 | GPT-Image-2.6 Flare javobi, o'lcham to'g'ri |
| 7 | Diktor ovozi (Gemini TTS, o'zbekcha) | sahna → Ovoz | <$0.01 | talaffuz, uslub (`voice_style`) |
| 8 | Video, Gemini Omni 5 s 720p, birinchi kadr bilan | sahna → Video | $0.35 | video sahna rasmidan boshlanadi |
| 9 | Video, Seedance 2.6 Flash 5 s 720p, birinchi kadr bilan | sahna → Video | $0.51 | `first_frame` qabul qilindi, kutish va yuklab olish |
| 10 | Sarlavha va tavsif (Claude) | Joylash | $0.02 | o'zbekcha matn, teglar |

**1-bo'lim jami: taxminan $1.15.** Ixtiyoriy: Seedance 2.6 (standart) 5 s — $1.26; OpenAI TTS — 2027-01-06 da yopiladi,
reestrda narxi yo'q (ilova tasdiq so'raydi), sinash shart emas.

## 2. 30–40 s lik multfilm (docs/video uchun)

Studiya → mavzu (masalan "Kirpi va ayiq do'stligi"), 36 s, bolalar, qahramon namunasi yoqilgan, "Sahna rasmidan
boshlash" yoqilgan, subtitr videoga yoziladi. Demo loyihada bu 4 sahna, jami 36 s video:

| Variant (bitta format) | Video | Rasm (4 sahna + 1 namuna) | Ovoz | Jami |
|---|---|---|---|---|
| Faqat rasmlar (videosiz, kamera harakati) | — | $0.17 | <$0.01 | **$0.17** |
| Gemini Omni 1.2 Flash, 720p | $2.50 | $0.17 | <$0.01 | **$2.67** |
| Seedance 2.6 Flash, 720p | $3.65 | $0.17 | <$0.01 | **$3.83** |
| Seedance 2.6, 720p | $9.10 | $0.17 | <$0.01 | **$9.27** |

Ssenariy (~$0.08) bunga qo'shiladi. 16:9 va 9:16 narxi bir xil; ikkala formatni alohida qilish — ikki baravar
(masalan Omni bilan ~$5.3 + ssenariy). Tejamli yo'l: 16:9 ni yaratib, 9:16 uchun o'sha rasmlarni "Rasmlar" rejimida
montaj qilish (~$0.17).

Sahna rasmlarini OpenAI bilan chizish (16:9 → 1536x864, 9:16 → 864x1536) taxminda "narxi noma'lum" bo'lib chiqadi:
bu o'lchamlar OpenAI narx jadvalida yo'q. Ilova tasdiq so'raydi; haqiqiy summani OpenAI kabinetidan ko'ring.

Natijani `docs/video/cartoon-16x9.mp4` (va `cartoon-9x16.mp4`) deb saqlang; ilova ko'rsatgan "Sarflandi: $…"
summasini `docs/video/BRIEF.md` ga yozing.

## 3. Joylash (bepul, lekin cheklovli)

| # | Nima | Eslatma |
|---|---|---|
| 11 | YouTube'ga yuklash | Google Cloud'da OAuth; tekshirilmagan ilova videolari **private**, kuniga ~6 ta |
| 12 | Instagram Reels | Business hisob + `PUBLIC_BASE_URL` (ochiq https, masalan tunnel) |

## Tavsiya etilgan tartib va umumiy summa

1-bo'lim (~$1.15) → 2-bo'limdan bitta Omni varianti (~$2.75 ssenariy bilan) → natija yaxshi bo'lsa, ikkinchi format.
**Hammasi bo'lib taxminan $4–7.** Biror bosqich kutilmagan xato bersa, to'xtating: xato matni va `GET /api/jobs/{id}/steps`
natijasini yuboring — tayyor qadamlar qayta to'lanmasdan davom ettiriladi.
