"""Hujjatlardagi havolalar mavjud fayllarga olib boradi; README'da eskirgan nomlar yo'q.

README'lar PyPI sahifasida ham ko'rsatiladi, shuning uchun ularda nisbiy yo'l yo'q: rasmlar
raw.githubusercontent.com, havolalar github.com/…/blob|tree/main/… — ular repo fayllariga qaytarib tekshiriladi.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# sdist'da docs/ yo'q — bu testlar faqat repo ichida ishlaydi
pytestmark = pytest.mark.skipif(not (ROOT / "docs" / "video").is_dir(), reason="docs/ yo'q (sdist)")
READMES = ["README.md", "README.en.md"]
DOCS = READMES + ["CHANGELOG.md", "SECURITY.md", "docs/RELEASE.md"]
REPO_URL = re.compile(r"https://(?:raw\.githubusercontent\.com/Abror5555/ai-content-studio/main|"
                      r"github\.com/Abror5555/ai-content-studio/(blob|tree|raw)/main)/([^?#)\s\"]+)")


def _links(text: str) -> list[str]:
    return [a or b for a, b in re.findall(r"\]\(([^)#\s]+)\)|src=\"([^\"]+)\"", text)]


@pytest.mark.parametrize("name", DOCS)
def test_links_exist(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    for target in _links(text):
        m = REPO_URL.match(target)
        if m:
            path = ROOT / m.group(2)
            assert path.exists(), f"{name}: {target}"
            if m.group(1) == "tree":
                assert path.is_dir(), f"{name}: {target}"
            elif m.group(1) == "blob":
                assert path.is_file(), f"{name}: {target}"
            continue
        if re.match(r"[a-z]+:", target):
            continue
        assert name not in READMES, f"{name}: nisbiy yo'l PyPI'da ishlamaydi — {target}"
        assert (ROOT / Path(name).parent / target).exists(), f"{name}: {target}"


@pytest.mark.parametrize("name", READMES)
def test_readme_images_are_absolute_raw_urls(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    images = re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)|<img[^>]+src=\"([^\"]+)\"", text)
    assert images
    for a, b in images:
        url = a or b
        assert url.startswith("https://raw.githubusercontent.com/Abror5555/ai-content-studio/main/"), url
        if url.split("?")[0].endswith(".svg"):
            assert url.endswith("?sanitize=true"), url  # SVG to'g'ri Content-Type bilan berilishi uchun


def test_readme_has_no_retired_instructions():
    for name in ("README.md", "README.en.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        for old in ("requirements.txt", "backend/app", "Veo video", "gpt-image-1 rasm", "Seedance 2.5"):
            assert old not in text, (name, old)


def test_screenshots_are_full_hd():
    shots = sorted((ROOT / "docs/video/screenshots").glob("0[1-8]-*.png"))
    assert len(shots) == 8
    for p in shots:
        head = p.read_bytes()[:24]
        assert head[:8] == b"\x89PNG\r\n\x1a\n"
        w, h = int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
        assert (w, h) == (1920, 1080), p.name
