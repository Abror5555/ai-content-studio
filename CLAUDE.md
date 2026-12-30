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

## Hozirgi tuzilma (v0.2, 1-bosqichda o'zgaradi)
- `backend/app` — FastAPI; `backend/tests` — pytest (`cd backend && pytest`).
- `web/` — Next.js (statik eksport), `web/android` — Capacitor.

## Testlar
- Kalitsiz va pulsiz ishlaydi; tashqi API'lar mock qilinadi.
- Lokal: `/home/claude/.venv-acs/bin/python -m pytest` (sessiya muhiti).
