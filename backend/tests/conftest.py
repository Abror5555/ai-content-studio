import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session", autouse=True)
def _env(tmp_path_factory):
    storage = tmp_path_factory.mktemp("storage")
    os.environ["STORAGE_DIR"] = str(storage)
    for k in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "BYTEPLUS_API_KEY",
              "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "INSTAGRAM_ACCESS_TOKEN", "APP_ACCESS_TOKEN"):
        os.environ[k] = ""
    from app.config import get_settings
    get_settings.cache_clear()
    yield
