# Reliz chiqarish: PyPI va Android APK

Bu amallarni faqat Siz bajarasiz (repo'ni ochiq qilish, PyPI'ga chiqarish va reliz — Sizning qaroringiz).
Quyidagilar bir martalik sozlash va har relizda bajariladigan qadamlar.

## 1. PyPI — Trusted Publishing (bir marta)

Token kerak emas: PyPI GitHub Actions'ga to'g'ridan-to'g'ri ishonadi.

1. https://pypi.org ga kiring → **Your account → Publishing → Add a new pending publisher**.
2. To'ldiring:
   - PyPI Project Name: `ai-content-studio`
   - Owner: `Abror5555`
   - Repository name: `ai-content-studio`
   - Workflow name: `publish.yml`
   - Environment name: `pypi`
3. GitHub'da repo → **Settings → Environments → New environment** → nomi `pypi`
   (xohlasangiz "Required reviewers" ga o'zingizni qo'ying — har chiqarishdan oldin tasdiq so'raydi).

## 2. Android APK imzosi (bir marta)

Keystore — APK imzosi. Uni yo'qotsangiz, ilovani yangilab bo'lmaydi: faylni va parolni xavfsiz joyda saqlang,
repo'ga qo'ymang (`.gitignore` da `*.jks` bor).

PowerShell'da (Android Studio yoki JDK o'rnatilgan bo'lsa `keytool` bor):

```powershell
keytool -genkeypair -v -keystore release.jks -alias acs -keyalg RSA -keysize 4096 -validity 10000
[Convert]::ToBase64String([IO.File]::ReadAllBytes("release.jks")) | Set-Clipboard
```

GitHub → repo → **Settings → Secrets and variables → Actions → New repository secret**:

| Secret | Qiymat |
|---|---|
| `ANDROID_KEYSTORE_BASE64` | buferdagi base64 matn |
| `ANDROID_KEYSTORE_PASSWORD` | keystore paroli |
| `ANDROID_KEY_ALIAS` | `acs` (yoki o'zingiz bergan nom) |
| `ANDROID_KEY_PASSWORD` | kalit paroli (keytool alohida so'ramagan bo'lsa keystore paroli bilan bir xil) |

So'ng shu sahifaning **Variables** bo'limida `ANDROID_RELEASE` = `true` qo'shing. Usiz APK ishi relizda o'tkazib yuboriladi.

## 3. Har reliz

1. `src/ai_content_studio/__init__.py` da `__version__` ni yangilang (masalan `0.3.0`), `CHANGELOG.md` ga yozing.
2. `main` ga qo'shing (PR orqali), testlar (`Tests` workflow) yashil bo'lsin.
3. GitHub → **Releases → Draft a new release** → teg `v0.3.0` → **Publish release**.
4. Avtomatik:
   - `Publish to PyPI`: teg = `__version__` tekshiruvi, veb yig'iladi, testlar, `python -m build`, `twine check`,
     so'ng PyPI'ga yuklanadi (`pypi` environment tasdig'idan keyin, agar yoqqan bo'lsangiz).
   - `Android APK`: imzolangan `ai-content-studio-0.3.0.apk` va uning `.sha256` fayli Release'ga biriktiriladi.
5. Tekshiruv: toza kompyuterda `pip install ai-content-studio` → `ai-content-studio`.

## Eslatmalar

- README rasmlari va havolalari to'liq manzil bilan (`https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/...`,
  `https://github.com/Abror5555/ai-content-studio/blob/main/...`) — PyPI sahifasida ham ishlaydi, lekin repo ochiq
  bo'lgandan va fayllar `main` ga qo'shilgandan keyin ko'rinadi. Shungacha GitHub va PyPI'da rasmlar ochilmaydi.
- `Publish to PyPI` relizda teg (`v0.3.0`) `__version__` ga teng bo'lmasa yoki versiyada `dev` (yoki `a`, `b`, `rc`)
  bo'lsa to'xtaydi — hech narsa yuklanmaydi. Tekshiruv qo'lda: `python scripts/check_release_version.py v0.3.0`.
- `Publish to PyPI` ni **Run workflow** (qo'lda) bilan ishga tushirish faqat yig'adi va tekshiradi (testlar, build,
  `twine check`) — PyPI'ga yuklamaydi. Natija `dist` artifact bo'lib qoladi.

- APK versiyasi tegdan olinadi: `v0.3.0` → versionName `0.3.0`, versionCode `300`.
- APK telefonda backend'ga ulanadi: kompyuterda `.env` ga `APP_ACCESS_TOKEN` yozing (tokensiz tarmoqqa ochilmaydi) va
  `ai-content-studio --host 0.0.0.0` ni ishga tushiring; ilovada Sozlamalar → backend manzili
  `http://<kompyuter IP>:8000` va o'sha token.
- Bu workflow'lar hali GitHub'da ishga tushirilmagan (repo'ga push qilinmagan). Birinchi relizdan oldin
  `Android APK` ni **Run workflow** (qo'lda) bilan sinab ko'rish mumkin — APK faqat artifact bo'lib qoladi.
