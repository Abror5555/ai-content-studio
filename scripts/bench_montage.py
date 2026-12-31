"""Montaj o'lchovi: N ta sintetik 8 s lik 1080p klip, hammasi fade, subtitr yozilgan.

    python scripts/bench_montage.py 150 --work /tmp/bench

Natija (vaqt, eng katta ffmpeg xotirasi, kesh hajmi, kadrlar) JSON qilib chiqariladi.
`resource` moduli faqat Linux/macOS'da bor.
"""
from __future__ import annotations

import argparse
import json
import os
import resource
import threading
import time
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("clips", type=int, nargs="?", default=150)
    ap.add_argument("--work", default="/tmp/acs-bench")
    ap.add_argument("--no-subtitles", action="store_true")
    a = ap.parse_args()
    work = Path(a.work)
    os.environ.setdefault("ACS_DATA_DIR", str(work / "data"))
    from ai_content_studio.services import ffmpeg_utils as fu
    from ai_content_studio.services import montage

    src = work / "clips"
    src.mkdir(parents=True, exist_ok=True)
    paths = []
    for i in range(a.clips):
        p = src / f"n{i}.mp4"
        if not p.exists():
            fu.run(["-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=30:duration=8",
                    "-f", "lavfi", "-i", f"sine=frequency={200 + i % 50 * 10}:sample_rate=48000:duration=8",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-shortest", str(p)])
        paths.append(p)
    spec = montage.MontageSpec(
        clips=[montage.ClipSpec(path=p, kind="video", duration=8, transition="fade" if i else "cut",
                                caption=f"{i + 1}-sahna. O'g'il bola g'ozni quvlab, bog'dan o'tib ketdi.")
               for i, p in enumerate(paths)],
        fmt="long", burn_subtitles=not a.no_subtitles)

    peak, stop = [0], threading.Event()

    def watch() -> None:
        root = Path(os.environ["ACS_DATA_DIR"]) / "cache" / "montage"
        while not stop.is_set():
            if root.exists():
                peak[0] = max(peak[0], sum(f.stat().st_size for f in root.rglob("*") if f.is_file()))
            stop.wait(5)

    threading.Thread(target=watch, daemon=True).start()
    out = work / f"film_{a.clips}.mp4"
    t0 = time.time()
    info = montage.render(spec, out)
    stop.set()
    print(json.dumps({
        "clips": a.clips, "seconds": round(time.time() - t0, 1),
        "peak_ffmpeg_rss_mb": round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024),
        "peak_cache_mb": round(peak[0] / 1e6), "out_mb": round(out.stat().st_size / 1e6),
        "frames_counted": fu.count_frames(out), "info": info,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
