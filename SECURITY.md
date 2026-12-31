# Xavfsizlik / Security

## Zaiflik haqida xabar berish / Reporting a vulnerability

Iltimos, zaiflikni ochiq issue sifatida yozmang. GitHub'dagi **Security → Report a vulnerability** (private
advisory) orqali yoki abrorkushshiyev@gmail.com ga yozing. 7 kun ichida javob berishga harakat qilaman.

Please do not open a public issue for security problems. Use **Security → Report a vulnerability** on GitHub
(private advisory) or email abrorkushshiyev@gmail.com.

Qo'llab-quvvatlanadigan versiya: oxirgi chiqarilgan versiya (hozir 0.3.x). / Supported: the latest release (0.3.x).

## Himoya qanday ishlaydi / How the app protects you

AI Content Studio — **bir foydalanuvchi uchun lokal ilova**. Standart holatda server faqat `127.0.0.1` da tinglaydi.

- **Tarmoqqa ochish faqat token bilan.** `--host 0.0.0.0` (yoki boshqa loopback bo'lmagan manzil) `APP_ACCESS_TOKEN`
  siz ishga tushmaydi; tarmoqdan kelgan tokensiz so'rov 503/401 oladi. Token `hmac.compare_digest` bilan solishtiriladi.
- **Host sarlavhasi tekshiriladi** (DNS rebinding'ga qarshi): faqat loopback nomlari va `ALLOWED_HOSTS`.
- **Origin tekshiruvi:** boshqa saytdan yuborilgan POST/PUT/DELETE (CSRF) 403 oladi; ruxsat etilganlar — o'z manzili,
  Capacitor ilovasi va `CORS_ORIGINS`.
- **Kalitlarni o'zgartirish** IP bo'yicha emas: token bilan yoki to'liq lokal so'rov (mijoz, server va Host loopback,
  proxy sarlavhalari yo'q) bo'lsa. Proxy orqasida "hamma lokal ko'rinishi" muammosi yopilgan.
- **Kalitlar brauzerga qaytmaydi.** `secrets.json` va `youtube_token.json` ma'lumotlar papkasida `0600` huquq bilan
  atomar yoziladi.
- **YouTube OAuth callback** xabarlari HTML-ekranlanadi, sahifada qat'iy CSP.
- **Pullik so'rovlar** narx tasdig'isiz boshlanmaydi (409 `cost_approval_required`).

## Windows haqida eslatma / Note on Windows

`0600` (faqat egasi o'qiydi) huquqi POSIX tizimlarida (Linux, macOS) ishlaydi. Windows'da `chmod` faqat "faqat
o'qish" bayrog'ini o'zgartiradi; fayl himoyasi papka ACL'iga bog'liq. Ma'lumotlar papkasi
(`%LOCALAPPDATA%\ai-content-studio`) standart holatda faqat Sizning Windows hisobingizga tegishli. Kompyuterni boshqa
odamlar bilan bitta hisobda ishlatsangiz, kalitlarni o'sha odamlar ham o'qiy oladi.

On Windows, `chmod 0600` only toggles the read-only flag; protection relies on the ACL of the data folder, which by
default belongs to your Windows account only.

## Tavsiyalar / Recommendations

- Internetga chiqarsangiz (VPS, tunnel): uzun tasodifiy `APP_ACCESS_TOKEN`, HTTPS (tunnel yoki reverse proxy),
  `ALLOWED_HOSTS` ga faqat o'z domeningiz.
- Har bir AI provayder kabinetida oylik xarajat limitini qo'ying.
- `.env` va `secrets.json` ni hech qachon git'ga qo'shmang (`.gitignore` da bor).
