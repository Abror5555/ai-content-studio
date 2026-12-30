"""Uzoq davom etadigan ishlar (Veo video, montaj, YouTube yuklash) uchun fon vazifalari.

Vazifalar xotirada saqlanadi va alohida oqimda bajariladi. Server qayta
ishga tushsa, tugallanmagan vazifalar yo'qoladi (yaratilgan fayllar qoladi).
"""
from __future__ import annotations

import threading
import time
import traceback
import uuid
from typing import Any, Callable

_jobs: dict[str, dict[str, Any]] = {}
_lock = threading.Lock()


class JobContext:
    def __init__(self, job_id: str):
        self.job_id = job_id

    def progress(self, value: float, message: str = "") -> None:
        update(self.job_id, progress=max(0.0, min(1.0, value)), message=message)


def update(job_id: str, **fields: Any) -> None:
    with _lock:
        if job_id in _jobs:
            _jobs[job_id].update(fields, updated_at=time.time())


def submit(kind: str, fn: Callable[[JobContext], dict], *, title: str = "") -> dict:
    job_id = uuid.uuid4().hex[:12]
    job = {
        "id": job_id, "kind": kind, "title": title, "status": "queued",
        "progress": 0.0, "message": "", "result": None, "error": None, "error_code": None, "error_detail": None,
        "created_at": time.time(), "updated_at": time.time(),
    }
    with _lock:
        _jobs[job_id] = job

    def run() -> None:
        update(job_id, status="running")
        try:
            result = fn(JobContext(job_id))
            update(job_id, status="done", progress=1.0, result=result)
        except Exception as exc:  # noqa: BLE001 — xatoni foydalanuvchiga ko'rsatamiz
            traceback.print_exc()
            detail = exc.as_dict() if hasattr(exc, "as_dict") else None
            update(job_id, status="error", error=str(exc), error_code=getattr(exc, "code", None), error_detail=detail)

    threading.Thread(target=run, daemon=True, name=f"job-{kind}-{job_id}").start()
    return dict(job)


def get(job_id: str) -> dict | None:
    with _lock:
        job = _jobs.get(job_id)
        return dict(job) if job else None


def list_jobs() -> list[dict]:
    with _lock:
        return sorted((dict(j) for j in _jobs.values()), key=lambda j: j["created_at"], reverse=True)
