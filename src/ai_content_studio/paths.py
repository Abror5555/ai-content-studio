"""Ma'lumotlar papkasi: kalitlar, fayllar, loyihalar va baza shu yerda turadi.

Ustunlik: `ACS_DATA_DIR` → `STORAGE_DIR` (v0.2 bilan moslik) → foydalanuvchi papkasi:
  Windows: %LOCALAPPDATA%\\ai-content-studio
  Linux:   ~/.local/share/ai-content-studio
  macOS:   ~/Library/Application Support/ai-content-studio
Ilova ishga tushirilgan papkaga hech narsa yozmaydi.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

APP_NAME = "ai-content-studio"

# v0.2 dagi `backend/storage` ichidan ko'chiriladigan narsalar
V02_ITEMS = ("assets", "projects", "assets.json", "secrets.json", "youtube_token.json")


def data_dir() -> Path:
    for var in ("ACS_DATA_DIR", "STORAGE_DIR"):
        value = os.environ.get(var, "").strip()
        if value:
            return Path(value).expanduser().resolve()
    from platformdirs import user_data_dir

    return Path(user_data_dir(APP_NAME, appauthor=False, roaming=False))


def env_file() -> Path:
    return data_dir() / ".env"


def import_v02(old_storage: Path, target: Path | None = None, *, env: Path | None = None) -> dict:
    """v0.2 ning `backend/storage` papkasidagi ma'lumotlarni nusxalaydi (asl fayllar o'chmaydi).

    Mavjud fayllar ustiga yozilmaydi. `env` berilsa (masalan `backend/.env`), u ham `.env` sifatida
    nusxalanadi (agar ma'lumotlar papkasida hali `.env` bo'lmasa).
    """
    old_storage = Path(old_storage).expanduser().resolve()
    if not old_storage.is_dir():
        raise FileNotFoundError(f"Papka topilmadi: {old_storage}")
    target = Path(target or data_dir())
    target.mkdir(parents=True, exist_ok=True)
    copied, skipped = [], []
    for name in V02_ITEMS:
        src = old_storage / name
        if not src.exists():
            continue
        dst = target / name
        if src.is_dir():
            dst.mkdir(parents=True, exist_ok=True)
            for f in src.rglob("*"):
                if f.is_file():
                    out = dst / f.relative_to(src)
                    if out.exists():
                        skipped.append(str(out))
                        continue
                    out.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(f, out)
                    copied.append(str(out))
        elif dst.exists():
            skipped.append(str(dst))
        else:
            shutil.copy2(src, dst)
            copied.append(str(dst))
    if env and Path(env).is_file():
        dst = target / ".env"
        if dst.exists():
            skipped.append(str(dst))
        else:
            shutil.copy2(env, dst)
            copied.append(str(dst))
    for private in ("secrets.json", "youtube_token.json", ".env"):
        p = target / private
        if p.exists():
            try:
                os.chmod(p, 0o600)
            except OSError:
                pass
    return {"target": str(target), "copied": copied, "skipped": skipped}
