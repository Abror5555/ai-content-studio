"""Studiya loyihalari (ssenariy + sahnalar + tayyor video) uchun JSON ombor.

Har bir loyiha `storage/projects/<id>.json` faylida saqlanadi.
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


def _dir() -> Path:
    d = get_settings().storage_dir / "projects"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _path(pid: str) -> Path:
    if not pid.isalnum():
        raise ValueError("Noto'g'ri loyiha identifikatori")
    return _dir() / f"{pid}.json"


def _new_scene_id() -> str:
    return uuid.uuid4().hex[:8]


def create(plan: dict[str, Any], settings: dict[str, Any]) -> dict:
    pid = uuid.uuid4().hex[:12]
    now = time.time()
    scenes = []
    for i, sc in enumerate(plan.get("scenes", [])):
        scenes.append({
            "id": _new_scene_id(), "index": i,
            "duration_seconds": sc.get("duration_seconds", 6),
            "location": sc.get("location", ""), "mood": sc.get("mood", ""),
            "image_prompt": sc.get("image_prompt", ""), "video_prompt": sc.get("video_prompt", ""),
            "narration": sc.get("narration", ""), "on_screen_text": sc.get("on_screen_text", ""),
            "transition": sc.get("transition", "cut"), "characters": list(sc.get("characters") or []),
            "image_asset_id": None, "audio_asset_id": None, "video_asset_id": None,
        })
    project = {
        "id": pid, "created_at": now, "updated_at": now,
        "title": plan.get("title", ""), "logline": plan.get("logline", ""),
        "description": plan.get("description", ""), "tags": plan.get("tags", []),
        "style_guide": plan.get("style_guide", ""),
        "characters": [{"name": c.get("name", ""), "description": c.get("description", ""), "ref_asset_id": None}
                       for c in plan.get("characters", []) if c.get("name")],
        "demo": bool(plan.get("demo")),
        "settings": {k: v for k, v in settings.items() if k not in ("approved_usd", "dry_run")},
        "scenes": scenes, "output_asset_id": None,
    }
    save(project)
    return project


def save(project: dict) -> dict:
    project["updated_at"] = time.time()
    for i, sc in enumerate(project.get("scenes", [])):
        sc["index"] = i
        if not sc.get("id"):
            sc["id"] = _new_scene_id()
    with _lock:
        p = _path(project["id"])
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(p)
    return project


def get(pid: str) -> dict | None:
    try:
        p = _path(pid)
    except ValueError:
        return None
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def update_scene(pid: str, scene_id: str, **fields: Any) -> dict:
    """Bitta sahnani atomar yangilaydi (fon vazifalari parallel yozganda ham)."""
    with _lock:
        project = get(pid)
        if not project:
            raise KeyError(pid)
        for sc in project["scenes"]:
            if sc["id"] == scene_id:
                sc.update(fields)
        project["updated_at"] = time.time()
        p = _path(pid)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(p)
    return project


def update_character(pid: str, index: int, **fields: Any) -> dict:
    """Bitta qahramonni atomar yangilaydi (masalan, namuna rasm)."""
    with _lock:
        project = get(pid)
        if not project:
            raise KeyError(pid)
        chars = project.setdefault("characters", [])
        if not 0 <= index < len(chars):
            raise IndexError(index)
        chars[index].update(fields)
        project["updated_at"] = time.time()
        p = _path(pid)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(project, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(p)
    return project


def list_projects() -> list[dict]:
    items = []
    for p in _dir().glob("*.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            continue
        cover = next((s.get("image_asset_id") for s in d.get("scenes", []) if s.get("image_asset_id")), None)
        items.append({"id": d["id"], "title": d.get("title", ""), "updated_at": d.get("updated_at", 0),
                      "scenes": len(d.get("scenes", [])), "demo": d.get("demo", False),
                      "format": d.get("settings", {}).get("format", "long"),
                      "cover_asset_id": cover, "output_asset_id": d.get("output_asset_id")})
    return sorted(items, key=lambda x: x["updated_at"], reverse=True)


def delete(pid: str) -> bool:
    try:
        p = _path(pid)
    except ValueError:
        return False
    if p.exists():
        p.unlink()
        return True
    return False
