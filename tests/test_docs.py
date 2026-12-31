"""Hujjatlardagi nisbiy havolalar mavjud fayllarga olib boradi; README'da eskirgan nomlar yo'q."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# sdist'da docs/ yo'q — bu testlar faqat repo ichida ishlaydi
pytestmark = pytest.mark.skipif(not (ROOT / "docs" / "video").is_dir(), reason="docs/ yo'q (sdist)")
DOCS = ["README.md", "README.en.md", "CHANGELOG.md", "SECURITY.md", "docs/RELEASE.md"]


@pytest.mark.parametrize("name", DOCS)
def test_relative_links_exist(name):
    text = (ROOT / name).read_text(encoding="utf-8")
    links = re.findall(r"\]\(([^)#\s]+)\)|src=\"([^\"]+)\"", text)
    for a, b in links:
        target = a or b
        if re.match(r"[a-z]+:", target):
            continue
        assert (ROOT / Path(name).parent / target).exists(), f"{name}: {target}"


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
