"""Uzoq vazifalar (video, montaj, yuklash) — SQLite'da saqlanadi va qayta yoqilganda davom etadi.

* `jobs.start(runner, params, title)` — davom ettirish mumkin bo'lgan vazifa. `runner` nomi `@jobs.runner(...)`
  bilan ro'yxatdan o'tgan funksiya; `params` JSON. Server qayta yoqilsa, vazifa shu nom va params bilan qayta
  ishga tushadi, tayyor qadamlar esa o'tkazib yuboriladi.
* `jobs.submit(kind, fn, title)` — davom ettirib bo'lmaydigan oddiy vazifa (YouTube'ga yuklash va h.k.);
  qayta yoqilganda "interrupted" bo'lib qoladi.
* `ctx.step(key, fn)` — bitta pullik qadam. `done` bo'lsa saqlangan natija qaytadi (pul sarflanmaydi);
  `ctx_step.set_external(id)` tashqi vazifa id'sini (masalan Seedance task) darhol saqlaydi — qayta yoqilganda
  yangi vazifa yaratilmay, eskisi kutiladi.
"""
from __future__ import annotations

import json
import threading
import time
import traceback
import uuid
from typing import Any, Callable

from . import costs, db
from .services import usage

RUNNERS: dict[str, Callable[["JobContext", dict], dict]] = {}
_threads: dict[str, threading.Thread] = {}
_lock = threading.Lock()

ACTIVE = ("queued", "running")


def runner(name: str):
    def deco(fn):
        RUNNERS[name] = fn
        return fn
    return deco


class StepContext:
    def __init__(self, job_id: str, key: str, external_id: str | None):
        self.job_id, self.key, self.external_id = job_id, key, external_id

    def set_external(self, external_id: str) -> None:
        """Tashqi vazifa id'sini darhol bazaga yozadi (pul to'langan so'rov shu id bilan qayta tiklanadi)."""
        self.external_id = external_id
        db.connect().execute("UPDATE steps SET external_id=?, status='submitted' WHERE job_id=? AND key=?",
                             (external_id, self.job_id, self.key))


class JobContext:
    def __init__(self, job_id: str):
        self.job_id = job_id

    def progress(self, value: float, message: str = "") -> None:
        update(self.job_id, progress=max(0.0, min(1.0, value)), message=message)

    def step(self, key: str, fn: Callable[[StepContext], Any], *, kind: str = "", provider: str = "",
             model: str = "") -> Any:
        return run_step(self.job_id, key, fn, kind=kind, provider=provider, model=model)

    def step_output(self, key: str) -> Any:
        r = db.connect().execute("SELECT status, output_json FROM steps WHERE job_id=? AND key=?",
                                 (self.job_id, key)).fetchone()
        return json.loads(r["output_json"]) if r and r["status"] == "done" and r["output_json"] else None


def run_step(job_id: str, key: str, fn: Callable[[StepContext], Any], *, kind: str = "", provider: str = "",
             model: str = "") -> Any:
    conn = db.connect()
    row = conn.execute("SELECT * FROM steps WHERE job_id=? AND key=?", (job_id, key)).fetchone()
    if row and row["status"] == "done":
        return json.loads(row["output_json"]) if row["output_json"] else None
    now = time.time()
    if row:
        conn.execute("UPDATE steps SET attempt=attempt+1, started_at=?, error=NULL, "
                     "status=CASE WHEN external_id IS NULL THEN 'pending' ELSE status END WHERE job_id=? AND key=?",
                     (now, job_id, key))
        external = row["external_id"]
    else:
        conn.execute("INSERT INTO steps(job_id, key, kind, status, provider, model, attempt, started_at) "
                     "VALUES(?,?,?,?,?,?,1,?)", (job_id, key, kind, "pending", provider, model, now))
        external = None
    sctx = StepContext(job_id, key, external)
    with usage.collect() as used:
        try:
            out = fn(sctx)
        except Exception as exc:
            conn.execute("UPDATE steps SET status=CASE WHEN external_id IS NULL THEN 'error' ELSE 'submitted' END, "
                         "error=? WHERE job_id=? AND key=?", (str(exc)[:2000], job_id, key))
            _ledger(job_id, key, used)  # muvaffaqiyatsiz bo'lsa ham to'langan qism hisobga olinadi
            raise
    usd = _ledger(job_id, key, used)
    models_used = ",".join(sorted({u.get("model", "") for u in used})) or model
    conn.execute("UPDATE steps SET status='done', output_json=?, cost_usd=cost_usd+?, model=?, finished_at=? "
                 "WHERE job_id=? AND key=?",
                 (json.dumps(out, ensure_ascii=False, default=str), usd, models_used, time.time(), job_id, key))
    return out


def _ledger(job_id: str, key: str, used: list[dict]) -> float:
    if not used:
        return 0.0
    conn = db.connect()
    total = 0.0
    for u in used:
        usd, _known = costs.usage_cost(u)
        total += usd
        conn.execute("INSERT INTO cost_ledger(job_id, step_key, provider, model, usage_json, usd, created_at) "
                     "VALUES(?,?,?,?,?,?,?)", (job_id, key, u.get("provider", ""), u.get("model", ""),
                                               json.dumps(u, ensure_ascii=False), usd, time.time()))
    conn.execute("UPDATE jobs SET cost_spent_usd=cost_spent_usd+? WHERE id=?", (total, job_id))
    return total


# --- vazifalar ------------------------------------------------------------------------------------------

_COLUMNS = ("kind", "runner", "title", "status", "progress", "message", "params_json", "result_json", "error",
            "error_code", "error_detail_json", "cost_estimate_usd", "cost_approved_usd", "cost_spent_usd",
            "attempts", "updated_at")


def update(job_id: str, **fields: Any) -> None:
    mapping = {"result": "result_json", "params": "params_json", "error_detail": "error_detail_json"}
    sets, vals = [], []
    for k, v in fields.items():
        col = mapping.get(k, k)
        if col not in _COLUMNS:
            continue
        if col.endswith("_json") and v is not None and not isinstance(v, str):
            v = json.dumps(v, ensure_ascii=False, default=str)
        sets.append(f"{col}=?")
        vals.append(v)
    sets.append("updated_at=?")
    vals.append(time.time())
    db.connect().execute(f"UPDATE jobs SET {', '.join(sets)} WHERE id=?", (*vals, job_id))


def _row(r) -> dict:
    return {
        "id": r["id"], "kind": r["kind"], "runner": r["runner"], "title": r["title"], "status": r["status"],
        "progress": r["progress"], "message": r["message"],
        "result": json.loads(r["result_json"]) if r["result_json"] else None,
        "error": r["error"], "error_code": r["error_code"],
        "error_detail": json.loads(r["error_detail_json"]) if r["error_detail_json"] else None,
        "cost_estimate_usd": r["cost_estimate_usd"], "cost_approved_usd": r["cost_approved_usd"],
        "cost_spent_usd": round(r["cost_spent_usd"] or 0.0, 4), "attempts": r["attempts"],
        "resumable": bool(r["runner"]), "created_at": r["created_at"], "updated_at": r["updated_at"],
    }


def get(job_id: str) -> dict | None:
    r = db.connect().execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    return _row(r) if r else None


def list_jobs(limit: int = 200) -> list[dict]:
    rows = db.connect().execute("SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,))
    return [_row(r) for r in rows]


def steps(job_id: str) -> list[dict]:
    rows = db.connect().execute("SELECT * FROM steps WHERE job_id=? ORDER BY started_at", (job_id,))
    return [{"key": r["key"], "kind": r["kind"], "status": r["status"], "model": r["model"],
             "external_id": r["external_id"], "attempt": r["attempt"], "cost_usd": round(r["cost_usd"], 4),
             "error": r["error"]} for r in rows]


def cost_summary(job_id: str) -> dict:
    """Vazifa narxi: taxmin, tasdiqlangan va (reestr narxlari bo'yicha) sarflangan summa, turi bo'yicha."""
    conn = db.connect()
    j = conn.execute("SELECT cost_estimate_usd, cost_approved_usd, cost_spent_usd FROM jobs WHERE id=?",
                     (job_id,)).fetchone()
    rows = conn.execute("SELECT l.usage_json, l.usd, s.kind FROM cost_ledger l LEFT JOIN steps s "
                        "ON s.job_id=l.job_id AND s.key=l.step_key WHERE l.job_id=?", (job_id,)).fetchall()
    by_kind: dict[str, float] = {}
    unknown = 0
    for r in rows:
        by_kind[r["kind"] or "other"] = by_kind.get(r["kind"] or "other", 0.0) + (r["usd"] or 0.0)
        if not costs.usage_cost(json.loads(r["usage_json"] or "{}"))[1]:
            unknown += 1
    return {"estimated_usd": j["cost_estimate_usd"] if j else None,
            "approved_usd": j["cost_approved_usd"] if j else None,
            "spent_usd": round((j["cost_spent_usd"] or 0.0) if j else 0.0, 6),
            "by_kind": {k: round(x, 6) for k, x in by_kind.items()}, "paid_calls": len(rows), "unknown_price_calls": unknown,
            "note": "Reestr narxlari bo'yicha hisob. Haqiqiy summa provayder kabinetida."}


def _insert(kind: str, title: str, *, runner_name: str | None, params: dict | None, **extra) -> str:
    job_id = uuid.uuid4().hex[:12]
    now = time.time()
    db.connect().execute(
        "INSERT INTO jobs(id, kind, runner, title, status, params_json, cost_estimate_usd, cost_approved_usd, "
        "created_at, updated_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
        (job_id, kind, runner_name, title, "queued", json.dumps(params, ensure_ascii=False) if params is not None else None,
         extra.get("cost_estimate_usd"), extra.get("cost_approved_usd"), now, now))
    return job_id


def _launch(job_id: str, fn: Callable[[JobContext], dict], kind: str) -> None:
    def run() -> None:
        db.connect().execute("UPDATE jobs SET status='running', attempts=attempts+1, error=NULL, error_code=NULL, "
                             "error_detail_json=NULL, updated_at=? WHERE id=?", (time.time(), job_id))
        try:
            result = fn(JobContext(job_id))
            update(job_id, status="done", progress=1.0, result=result, message="Tayyor")
        except Exception as exc:  # noqa: BLE001 — xatoni foydalanuvchiga ko'rsatamiz
            traceback.print_exc()
            detail = exc.as_dict() if hasattr(exc, "as_dict") else None
            update(job_id, status="error", error=str(exc), error_code=getattr(exc, "code", None),
                   error_detail=detail)
        finally:
            with _lock:
                _threads.pop(job_id, None)

    t = threading.Thread(target=run, daemon=True, name=f"job-{kind}-{job_id}")
    with _lock:
        _threads[job_id] = t
    t.start()


def submit(kind: str, fn: Callable[[JobContext], dict], *, title: str = "") -> dict:
    """Davom ettirib bo'lmaydigan vazifa."""
    job_id = _insert(kind, title, runner_name=None, params=None)
    _launch(job_id, fn, kind)
    return get(job_id)


def start(runner_name: str, params: dict, *, title: str = "", kind: str | None = None, **extra) -> dict:
    """Davom ettirish mumkin bo'lgan vazifa: `RUNNERS[runner_name](ctx, params)`."""
    if runner_name not in RUNNERS:
        raise KeyError(runner_name)
    job_id = _insert(kind or runner_name, title, runner_name=runner_name, params=params, **extra)
    _launch(job_id, lambda ctx: RUNNERS[runner_name](ctx, params), kind or runner_name)
    return get(job_id)


def resume(job_id: str) -> dict:
    """To'xtagan (interrupted) yoki xato bilan tugagan vazifani o'sha joyidan davom ettiradi."""
    r = db.connect().execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not r:
        raise KeyError(job_id)
    if r["status"] in ACTIVE and job_id in _threads:
        return _row(r)
    if not r["runner"] or r["runner"] not in RUNNERS:
        raise ValueError("Bu vazifani davom ettirib bo'lmaydi, uni qaytadan boshlang.")
    params = json.loads(r["params_json"] or "{}")
    update(job_id, status="queued", message="Davom ettirilmoqda")
    _launch(job_id, lambda ctx: RUNNERS[r["runner"]](ctx, params), r["kind"])
    return get(job_id)


def recover(auto_resume: bool = True) -> list[str]:
    """Server yoqilganda: tugallanmagan vazifalar `interrupted`; davom ettirsa bo'ladiganlari qayta ishga tushadi."""
    conn = db.connect()
    rows = conn.execute("SELECT id, runner FROM jobs WHERE status IN ('queued','running')").fetchall()
    resumed = []
    for r in rows:
        if r["id"] in _threads:
            continue
        update(r["id"], status="interrupted", message="Server qayta yoqildi")
        if auto_resume and r["runner"] in RUNNERS:
            resume(r["id"])
            resumed.append(r["id"])
    return resumed


def wait_all(timeout: float = 30.0) -> None:
    """Testlar uchun: ishlayotgan oqimlar tugashini kutadi."""
    end = time.time() + timeout
    while time.time() < end:
        with _lock:
            alive = [t for t in _threads.values() if t.is_alive()]
        if not alive:
            return
        time.sleep(0.05)
