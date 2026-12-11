"""YouTube Data API v3: OAuth ulanish va video yuklash (Shorts va uzun video).

Muhim cheklovlar:
- Google tekshiruvidan (audit) o'tmagan loyihadagi API orqali yuklangan videolar
  avtomatik "private" bo'ladi. Ularni YouTube Studio'da qo'lda ochiq qilish mumkin.
- Standart kvota kuniga 10 000 birlik, bitta yuklash taxminan 1600 birlik,
  ya'ni kuniga taxminan 6 ta video.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from ..config import get_settings

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]

_pending: dict[str, str | None] = {}  # state -> code_verifier


def _token_path() -> Path:
    return get_settings().storage_dir / "youtube_token.json"


def _client_config() -> dict:
    s = get_settings()
    if not (s.youtube_client_id and s.youtube_client_secret):
        raise RuntimeError("YOUTUBE_CLIENT_ID va YOUTUBE_CLIENT_SECRET sozlanmagan")
    return {
        "web": {
            "client_id": s.youtube_client_id,
            "client_secret": s.youtube_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [s.youtube_redirect_uri],
        }
    }


def _flow(state: str | None = None):
    from google_auth_oauthlib.flow import Flow

    flow = Flow.from_client_config(_client_config(), scopes=SCOPES, state=state)
    flow.redirect_uri = get_settings().youtube_redirect_uri
    return flow


def auth_url() -> str:
    flow = _flow()
    url, state = flow.authorization_url(access_type="offline", include_granted_scopes="true", prompt="consent")
    _pending[state] = getattr(flow, "code_verifier", None)
    return url


def handle_callback(state: str, code: str) -> None:
    if state not in _pending:
        raise RuntimeError("Noma'lum yoki eskirgan OAuth holati. Ulanishni qaytadan boshlang.")
    verifier = _pending.pop(state)
    flow = _flow(state)
    if verifier:
        flow.code_verifier = verifier
    flow.fetch_token(code=code)
    _token_path().write_text(flow.credentials.to_json(), encoding="utf-8")


def _credentials():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    p = _token_path()
    if not p.exists():
        return None
    creds = Credentials.from_authorized_user_info(json.loads(p.read_text(encoding="utf-8")), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        p.write_text(creds.to_json(), encoding="utf-8")
    return creds


def status() -> dict:
    s = get_settings()
    configured = bool(s.youtube_client_id and s.youtube_client_secret)
    creds = _credentials() if configured else None
    info: dict = {"configured": configured, "connected": bool(creds)}
    if creds:
        try:
            from googleapiclient.discovery import build

            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
            items = yt.channels().list(part="snippet", mine=True).execute().get("items", [])
            if items:
                info["channel"] = {"id": items[0]["id"], "title": items[0]["snippet"]["title"]}
        except Exception as exc:  # noqa: BLE001
            info["warning"] = str(exc)[:300]
    return info


def disconnect() -> None:
    _token_path().unlink(missing_ok=True)


def upload(
    path: Path,
    *,
    title: str,
    description: str,
    tags: list[str],
    privacy: str = "private",
    shorts: bool = False,
    language: str = "",
    made_for_kids: bool = False,
    on_progress: Callable[[float, str], None] | None = None,
) -> dict:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload

    creds = _credentials()
    if not creds:
        raise RuntimeError("YouTube hisobi ulanmagan. Sozlamalar sahifasida ulaning.")
    if shorts and "#shorts" not in (title + description).lower():
        description = (description + "\n\n#Shorts").strip()
    body = {
        "snippet": {"title": title[:100], "description": description[:5000], "tags": tags[:30], "categoryId": "22"},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": made_for_kids},
    }
    if language:
        body["snippet"]["defaultLanguage"] = language
        body["snippet"]["defaultAudioLanguage"] = language

    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    media = MediaFileUpload(str(path), mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True)
    request = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        st, response = request.next_chunk()
        if st and on_progress:
            on_progress(st.progress(), "YouTube'ga yuklanmoqda")
    vid = response["id"]
    return {
        "video_id": vid,
        "url": f"https://youtu.be/{vid}" if not shorts else f"https://youtube.com/shorts/{vid}",
        "privacy": response.get("status", {}).get("privacyStatus", privacy),
    }
