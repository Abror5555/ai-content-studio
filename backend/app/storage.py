"""Fayllar (rasm, video, audio) uchun oddiy lokal ombor.

Har bir fayl `storage/assets/<id>.<ext>` ga yoziladi, metama'lumot esa
`storage/assets.json` indeksida saqlanadi.
"""
from __future__ import annotations

import json
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from .config import get_settings

_lock = threading.Lock()

KIND_BY_EXT = {
    "png": "image", "jpg": "image", "jpeg": "image", "webp": "image",
    "mp4": "video", "mov": "video", "webm": "video",
    "mp3": "audio", "wav": "audio", "m4a": "audio", "ogg": "audio",
}


def _root() -> Path:
    root = get_settings().storage_dir
    (root / "assets").mkdir(parents=True, exist_ok=True)
    return root


def _index_path() -> Path:
    return _root() / "assets.json"


def _load() -> dict[str, dict[str, Any]]:
    p = _index_path()
    if not p.exists():
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def _save(data: dict[str, dict[str, Any]]) -> None:
    tmp = _index_path().with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(_index_path())


def new_path(ext: str) -> tuple[str, Path]:
    asset_id = uuid.uuid4().hex[:12]
    return asset_id, _root() / "assets" / f"{asset_id}.{ext.lower()}"


def register(asset_id: str, path: Path, *, source: str, prompt: str = "", meta: dict | None = None) -> dict:
    ext = path.suffix.lstrip(".").lower()
    item = {
        "id": asset_id,
        "filename": path.name,
        "kind": KIND_BY_EXT.get(ext, "file"),
        "source": source,
        "prompt": prompt,
        "size": path.stat().st_size,
        "created_at": time.time(),
        "url": f"/media/{path.name}",
        "meta": meta or {},
    }
    with _lock:
        data = _load()
        data[asset_id] = item
        _save(data)
    return item


def save_bytes(content: bytes, ext: str, *, source: str, prompt: str = "", meta: dict | None = None) -> dict:
    asset_id, path = new_path(ext)
    path.write_bytes(content)
    return register(asset_id, path, source=source, prompt=prompt, meta=meta)


def get(asset_id: str) -> dict | None:
    return _load().get(asset_id)


def path_of(asset_id: str) -> Path:
    item = get(asset_id)
    if not item:
        raise KeyError(asset_id)
    return _root() / "assets" / item["filename"]


def list_assets(kind: str | None = None) -> list[dict]:
    items = sorted(_load().values(), key=lambda x: x["created_at"], reverse=True)
    return [i for i in items if kind is None or i["kind"] == kind]


def delete(asset_id: str) -> bool:
    with _lock:
        data = _load()
        item = data.pop(asset_id, None)
        if not item:
            return False
        (_root() / "assets" / item["filename"]).unlink(missing_ok=True)
        _save(data)
    return True


def media_dir() -> Path:
    return _root() / "assets"
