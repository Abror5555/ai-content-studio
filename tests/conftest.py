import os

import pytest

# Testlar tizimdagi ffmpeg'ga emas, imageio-ffmpeg ichidagi nusxaga tayanadi
# (foydalanuvchida FFmpeg o'rnatilmagan holat).
os.environ.pop("IMAGEIO_FFMPEG_EXE", None)
os.environ.pop("ACS_FFMPEG", None)


@pytest.fixture(scope="session", autouse=True)
def _env(tmp_path_factory):
    data = tmp_path_factory.mktemp("data")
    os.environ["ACS_DATA_DIR"] = str(data)
    os.environ.pop("STORAGE_DIR", None)
    for k in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "BYTEPLUS_API_KEY",
              "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "INSTAGRAM_ACCESS_TOKEN", "APP_ACCESS_TOKEN"):
        os.environ[k] = ""
    from ai_content_studio.config import get_settings
    get_settings.cache_clear()
    yield
