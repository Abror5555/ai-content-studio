"""Fayllar (rasm, video, audio) uchun lokal ombor.

Har fayl `<ma'lumotlar papkasi>/assets/<id>.<ext>` ga yoziladi, indeks esa SQLite'dagi `assets` jadvalida
(v0.2 da `assets.json` edi; birinchi ishga tushishda avtomatik ko'chiriladi).
"""
from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

from . import db
from .config import get_settings

KIND_BY_EXT = {
    "png": "image", "jpg": "image", "jpeg": "image", "webp": "image",
    "mp4": "video", "mov": "video", "webm": "video",
    "mp3": "audio", "wav": "audio", "m4a": "audio", "ogg": "audio",
}


def _root() -> Path:
    root = get_settings().storage_dir
    (root / "assets").mkdir(parents=True, exist_ok=True)
    return root


def _row(r) -> dict[str, Any]:
    return {"id": r["id"], "filename": r["filename"], "kind": r["kind"], "source": r["source"], "prompt": r["prompt"],
            "size": r["size"], "created_at": r["created_at"], "url": f"/media/{r['filename']}",
            "meta": json.loads(r["meta_json"] or "{}")}


def new_path(ext: str) -> tuple[str, Path]:
    asset_id = uuid.uuid4().hex[:12]
    return asset_id, _root() / "assets" / f"{asset_id}.{ext.lower()}"


def register(asset_id: str, path: Path, *, source: str, prompt: str = "", meta: dict | None = None) -> dict:
    ext = path.suffix.lstrip(".").lower()
    item = (asset_id, path.name, KIND_BY_EXT.get(ext, "file"), source, prompt, path.stat().st_size,
            json.dumps(meta or {}, ensure_ascii=False), time.time())
    db.connect().execute("INSERT OR REPLACE INTO assets(id, filename, kind, source, prompt, size, meta_json, created_at) "
                         "VALUES(?,?,?,?,?,?,?,?)", item)
    return get(asset_id)


def save_bytes(content: bytes, ext: str, *, source: str, prompt: str = "", meta: dict | None = None) -> dict:
    asset_id, path = new_path(ext)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(content)
    tmp.replace(path)  # yarim yozilgan fayl hech qachon asl nom bilan qolmaydi
    return register(asset_id, path, source=source, prompt=prompt, meta=meta)


def get(asset_id: str | None) -> dict | None:
    if not asset_id:
        return None
    r = db.connect().execute("SELECT * FROM assets WHERE id=?", (asset_id,)).fetchone()
    return _row(r) if r else None


def path_of(asset_id: str) -> Path:
    item = get(asset_id)
    if not item:
        raise KeyError(asset_id)
    return _root() / "assets" / item["filename"]


def list_assets(kind: str | None = None) -> list[dict]:
    conn = db.connect()
    rows = (conn.execute("SELECT * FROM assets WHERE kind=? ORDER BY created_at DESC", (kind,)) if kind
            else conn.execute("SELECT * FROM assets ORDER BY created_at DESC"))
    return [_row(r) for r in rows]


def delete(asset_id: str) -> bool:
    item = get(asset_id)
    if not item:
        return False
    db.connect().execute("DELETE FROM assets WHERE id=?", (asset_id,))
    (_root() / "assets" / item["filename"]).unlink(missing_ok=True)
    return True


def media_dir() -> Path:
    return _root() / "assets"
