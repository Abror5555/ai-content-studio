"""Sozlamalar → Modellar: har rol uchun model tanlash (model nomlari `models.py` reestrida)."""
from fastapi import APIRouter, HTTPException, Request

from .. import models
from ..schemas import ModelSettingsUpdate
from ..security import can_edit_secrets

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("/models")
def get_models(request: Request):
    return {"roles": models.status_report(), "checked": models.CHECKED, "sources": models.SOURCES,
            "can_edit": can_edit_secrets(request.scope)}


@router.put("/models")
def put_models(req: ModelSettingsUpdate, request: Request):
    if not can_edit_secrets(request.scope):
        raise HTTPException(403, "Modellarni faqat backend ishlayotgan kompyuterdan yoki APP_ACCESS_TOKEN bilan "
                                 "o'zgartirish mumkin.")
    try:
        models.save_overrides(req.models)
    except models.ModelUnavailable as exc:
        raise HTTPException(409, exc.as_dict()) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    return {"roles": models.status_report(), "checked": models.CHECKED, "can_edit": True}
