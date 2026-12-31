"""Reliz himoyasi: publish.yml teg ≠ __version__ yoki "dev" versiyada to'xtaydi; qo'lda ishga tushirish yuklamaydi."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "publish.yml"
SCRIPT = ROOT / "scripts" / "check_release_version.py"
if not SCRIPT.exists():  # sdist'da scripts/ yo'q
    pytest.skip("scripts/ yo'q (sdist)", allow_module_level=True)

_spec = importlib.util.spec_from_file_location("check_release_version", SCRIPT)
crv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(crv)


@pytest.mark.parametrize("tag,version,ok", [
    ("v0.3.0", "0.3.0", True),
    ("0.3.0", "0.3.0", True),
    ("v0.3.1", "0.3.0", False),          # teg boshqa
    ("v0.3.0", "0.3.0.dev0", False),     # dev versiya
    ("v0.3.0.dev0", "0.3.0.dev0", False),  # teg teng, lekin dev
    ("v0.3.0rc1", "0.3.0rc1", False),    # oldindan-reliz
    ("v0.3.0a1", "0.3.0a1", False),
    ("", "0.3.0", False),
    ("v0.3", "0.3.0", False),
])
def test_tag_and_version_rules(tag, version, ok):
    assert (crv.problems(tag, version) == []) is ok


def test_dist_files_must_match_version():
    good = ["ai_content_studio-0.3.0-py3-none-any.whl", "ai_content_studio-0.3.0.tar.gz"]
    assert crv.problems("v0.3.0", "0.3.0", good) == []
    bad = crv.problems("v0.3.0", "0.3.0", ["ai_content_studio-0.3.0.dev0-py3-none-any.whl", "other.zip"])
    assert len(bad) == 2


def test_current_version_is_not_released_by_accident():
    v = crv.package_version()
    assert crv.problems(f"v{v}", v) == [] or "dev" in v  # dev versiya relizda to'xtaydi
    if "dev" in v:
        assert crv.main([f"v{v}"]) == 1


@pytest.mark.skipif(not WORKFLOW.exists(), reason=".github/workflows bu nusxada yo'q")
def test_publish_workflow_guards():
    yaml = pytest.importorskip("yaml")
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    on = wf.get("on", wf.get(True))  # YAML 1.1: "on" kaliti True bo'lib o'qiladi
    assert "release" in on and "workflow_dispatch" in on
    build, publish = wf["jobs"]["build"], wf["jobs"]["publish"]
    # Yuklash faqat Release'da; qo'lda ishga tushirish faqat yig'adi
    assert publish["if"].replace(" ", "") == "github.event_name=='release'"
    assert publish["needs"] == "build"
    assert not any("pypi-publish" in str(s.get("uses", "")) for s in build["steps"])
    checks = [s for s in build["steps"] if "check_release_version.py" in str(s.get("run", ""))]
    assert len(checks) == 2 and all(s["if"].replace(" ", "") == "github.event_name=='release'" for s in checks)
    first_run = next(i for i, s in enumerate(build["steps"]) if "run" in s)
    assert "check_release_version.py" in build["steps"][first_run]["run"]  # npm/pytest dan oldin to'xtaydi
    assert any("--dist" in s["run"] for s in checks)
    for s in checks:  # teg skriptga env orqali beriladi (ifoda run ichiga qo'yilmaydi)
        assert "${{" not in s["run"] and "release.tag_name" in s["env"]["TAG"]
