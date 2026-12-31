"""Reliz tegi paket versiyasiga tengligini tekshiradi (publish.yml, faqat `release` hodisasida).

    python scripts/check_release_version.py v0.3.0            # teg va __version__
    python scripts/check_release_version.py v0.3.0 --dist dist  # + yig'ilgan fayllar shu versiyada

To'xtatadi (chiqish kodi 1): teg bo'sh, teg ≠ __version__ ("v" old qo'shimchasi olib tashlanadi), versiyada "dev"
(yoki boshqa oldindan-reliz belgisi: a, b, rc), yoki dist ichida boshqa versiyadagi fayl bor.
Paket import qilinmaydi — versiya `src/ai_content_studio/__init__.py` matnidan o'qiladi.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INIT = ROOT / "src" / "ai_content_studio" / "__init__.py"
PRE_RELEASE = re.compile(r"(dev|a|b|rc)\d*", re.I)


def package_version(init: Path = INIT) -> str:
    m = re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']', init.read_text(encoding="utf-8"), re.M)
    if not m:
        raise ValueError(f"__version__ topilmadi: {init}")
    return m.group(1)


def problems(tag: str, version: str, dist_files: list[str] | None = None) -> list[str]:
    out: list[str] = []
    tag = (tag or "").strip()
    if not tag:
        return ["reliz tegi bo'sh"]
    wanted = tag[1:] if tag[:1] in ("v", "V") else tag
    if wanted != version:
        out.append(f"teg {tag!r} paket versiyasiga ({version!r}) teng emas")
    if "dev" in version.lower() or PRE_RELEASE.search(version.split("+")[0].split(".")[-1]):
        out.append(f"versiya {version!r} reliz emas (dev / oldindan-reliz) — PyPI'ga chiqarilmaydi")
    for name in dist_files or []:
        # ai_content_studio-0.3.0-py3-none-any.whl, ai_content_studio-0.3.0.tar.gz
        m = re.match(r"ai_content_studio-([^-]+?)(?:\.tar\.gz|-.+\.whl)$", name)
        if not m or m.group(1) != version:
            out.append(f"dist fayli {name!r} versiyasi {version!r} emas")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("tag")
    ap.add_argument("--dist", type=Path, help="yig'ilgan fayllar papkasi")
    args = ap.parse_args(argv)
    version = package_version()
    files = sorted(p.name for p in args.dist.iterdir() if p.is_file()) if args.dist else None
    if files is not None and not files:
        print(f"XATO: {args.dist} bo'sh", file=sys.stderr)
        return 1
    errs = problems(args.tag, version, files)
    for e in errs:
        print(f"XATO: {e}", file=sys.stderr)
    if not errs:
        print(f"OK: teg {args.tag} = versiya {version}" + (f", {len(files)} fayl" if files else ""))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
