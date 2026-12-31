"""`ai-content-studio` buyrug'i: serverni yoqadi va brauzerda ilovani ochadi.

    ai-content-studio                      # http://127.0.0.1:8000 , brauzer ochiladi
    ai-content-studio --port 8010 --no-browser
    ai-content-studio --data-dir D:\\studio
    ai-content-studio --import-v02 C:\\my_project\\mantajor\\ai-content-studio\\backend\\storage
    ai-content-studio --host 0.0.0.0       # tarmoq uchun: APP_ACCESS_TOKEN majburiy
"""
from __future__ import annotations

import argparse
import ipaddress
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

from . import __version__

LOOPBACK_NAMES = {"localhost", "localhost.localdomain", "ip6-localhost"}


def is_loopback(host: str) -> bool:
    host = host.strip().strip("[]").lower()
    if host in LOOPBACK_NAMES:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def port_free(host: str, port: int) -> bool:
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    with socket.socket(family, socket.SOCK_STREAM) as s:
        if os.name != "nt":
            # Yaqinda yopilgan server ulanishlari (TIME_WAIT) portni "band" ko'rsatmasin — uvicorn ham shunday bog'lanadi.
            # Tinglayotgan boshqa jarayon bo'lsa bind baribir xato beradi. Windows'da bu bayroq boshqacha ishlaydi.
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((host, port))
        except OSError:
            return False
    return True


def lan_addresses() -> list[str]:
    """Kompyuterning tarmoqdagi IPv4 manzillari (APK ulanishi uchun)."""
    found: set[str] = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            found.add(info[4][0])
    except OSError:
        pass
    try:  # standart yo'nalish bo'yicha manzil (paket yuborilmaydi)
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))
            found.add(s.getsockname()[0])
    except OSError:
        pass
    return sorted(ip for ip in found if not is_loopback(ip))


def browser_url(url: str, token: str) -> str:
    """Token bo'lsa brauzer `#token=...` bilan ochiladi: veb uni saqlaydi va manzildan o'chiradi.
    `#` qismi serverga yuborilmaydi (jurnallarda ko'rinmaydi)."""
    from urllib.parse import quote

    return f"{url}#token={quote(token, safe='')}" if token else url


def _open_when_ready(url: str, health: str, timeout: float = 30.0) -> None:
    end = time.time() + timeout
    while time.time() < end:
        try:
            with urllib.request.urlopen(health, timeout=2) as r:  # noqa: S310 — faqat lokal manzil
                if r.status == 200:
                    webbrowser.open(url)
                    return
        except OSError:
            time.sleep(0.4)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ai-content-studio",
                                description="AI Content Studio: mavzudan tayyor filmgacha.")
    p.add_argument("--host", default=os.environ.get("ACS_HOST", "127.0.0.1"),
                   help="Server manzili (standart 127.0.0.1). Tarmoq uchun APP_ACCESS_TOKEN majburiy.")
    p.add_argument("--port", type=int, default=int(os.environ.get("ACS_PORT", "8000")), help="Port (standart 8000)")
    p.add_argument("--data-dir", help="Ma'lumotlar papkasi (standart: foydalanuvchi papkasi)")
    p.add_argument("--no-browser", action="store_true", help="Brauzerni ochmaslik")
    p.add_argument("--import-v02", metavar="STORAGE_DIR",
                   help="v0.2 dagi backend/storage papkasidan ma'lumotlarni nusxalash va chiqish")
    p.add_argument("--version", action="version", version=f"ai-content-studio {__version__}")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.data_dir:
        os.environ["ACS_DATA_DIR"] = str(Path(args.data_dir).expanduser().resolve())
    os.environ["ACS_PORT"] = str(args.port)
    os.environ["ACS_BIND_HOST"] = args.host

    from . import paths
    from .config import get_settings

    if args.import_v02:
        src = Path(args.import_v02)
        env = src.parent / ".env"
        result = paths.import_v02(src, env=env if env.is_file() else None)
        print(f"Ma'lumotlar papkasi: {result['target']}")
        print(f"Nusxalandi: {len(result['copied'])} ta fayl, o'tkazib yuborildi (allaqachon bor): {len(result['skipped'])}")
        return 0

    settings = get_settings()
    if not is_loopback(args.host) and not settings.app_access_token:
        print("Xato: server 127.0.0.1 dan boshqa manzilda ochilmoqda, lekin APP_ACCESS_TOKEN o'rnatilmagan.\n"
              f"Tokenni {paths.env_file()} fayliga APP_ACCESS_TOKEN=... deb yozing yoki muhit o'zgaruvchisi qiling.\n"
              "Tokensiz tarmoqdagi har kim kalitlaringiz bilan pullik so'rov yubora oladi.", file=sys.stderr)
        return 2
    if not is_loopback(args.host):
        # Tarmoqdan kirish uchun Host ro'yxatiga kompyuter manzillari qo'shiladi (token baribir majburiy)
        hosts = [h for h in settings.allowed_hosts.split(",") if h.strip()]
        hosts += [args.host] if args.host not in ("0.0.0.0", "::") else lan_addresses()
        os.environ["ALLOWED_HOSTS"] = ",".join(dict.fromkeys(hosts))
        get_settings.cache_clear()
        settings = get_settings()
        print(f"Tarmoqdan kirish: {', '.join(f'http://{h}:{args.port}' for h in hosts) or '-'} "
              "(Android ilova Sozlamalarida shu manzil va APP_ACCESS_TOKEN kiritiladi)")
    if not port_free(args.host, args.port):
        print(f"Xato: {args.port}-port band. Boshqa port tanlang, masalan: ai-content-studio --port {args.port + 1}\n"
              "Eslatma: YouTube ulanishi uchun Google Cloud'dagi redirect URI ham shu portga mos bo'lishi kerak.",
              file=sys.stderr)
        return 1

    import uvicorn

    shown = "127.0.0.1" if args.host in ("0.0.0.0", "::") else args.host
    url = f"http://{'[' + shown + ']' if ':' in shown else shown}:{args.port}/"
    print(f"AI Content Studio {__version__}\n  Manzil: {url}\n  Ma'lumotlar: {settings.storage_dir}\n"
          "  To'xtatish: Ctrl+C")
    if not args.no_browser:
        threading.Thread(target=_open_when_ready, args=(browser_url(url, settings.app_access_token),
                                                        url + "api/health"), daemon=True).start()

    from .main import app

    # proxy_headers=False: X-Forwarded-For'ga ishonilmaydi (tunnel ortida hamma "lokal" ko'rinmasin)
    uvicorn.run(app, host=args.host, port=args.port, proxy_headers=False, log_level="info")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
