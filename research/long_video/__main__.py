"""Uzun video analizi komutları. Operatörün tek bir kayıtla çalışması içindir.

Karşılaştırma ve ölçüm ortak yürütücüdedir: `python -m research.runner evaluate-long-video`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
for entry in (ROOT, ROOT / "project"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from research.long_video.events import clock  # noqa: E402
from research.long_video.job import JobError, analyze, finalize, read_json, request_stop  # noqa: E402
from research.long_video.review import DECISIONS, decide, reviewed_events  # noqa: E402
from research.long_video.video import VideoError  # noqa: E402


DEFAULT_CONFIG = ROOT / "research/configs/long_video.json"


def profile(path: Path, name: str | None) -> dict:
    data = read_json(path)
    name = name or data["default_profile"]
    if name not in data["profiles"]:
        raise JobError(f"Profil yok: {name}. Seçenekler: {', '.join(data['profiles'])}")
    return data["profiles"][name]


def show_progress(info: dict) -> None:
    percent = "%  ?  " if info["percent"] is None else f"%{info['percent']:5.1f}"
    total = "?" if info["duration_s"] is None else clock(info["duration_s"])[:8]
    eta = "?" if info["eta_s"] is None else clock(info["eta_s"])[:8]
    print(f"{percent}  {clock(info['analyzed_s'])[:8]} / {total}  hız {info['speed_x']:.1f}x  kalan {eta}", file=sys.stderr, flush=True)


def _span(text: str) -> tuple[float, float]:
    low, high = (float(part) for part in text.split("-"))
    return low, high


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m research.long_video", description="Uzun CCTV kaydı tarama ve inceleme")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("analyze", help="Videoyu tarar. Yarım kalan işi aynı komut sürdürür.")
    run.add_argument("video", type=Path)
    again = commands.add_parser("finalize", help="Videoyu yeniden taramadan aralık ve klipleri yeniler")
    window = commands.add_parser("app", help="Uygulamayı açar: video seçme, canlı izleme ve klip onayı tek pencerede")
    window.add_argument("--no-window", action="store_true", help="Pencere açmaz, tarayıcı adresini yazar")
    window.add_argument("--port", type=int, default=8765)
    window.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    live = commands.add_parser("live", help="Analizi adım adım gösteren pencereyi açar. Dosyaya yazmaz.")
    live.add_argument("video", type=Path)
    live.add_argument("--start", type=float, default=0.0, help="Başlangıç saniyesi")
    live.add_argument("--end", type=float, help="Bitiş saniyesi")
    live.add_argument("--truth", type=_span, action="append", default=[], help="Bilinen gerçek olay, örnek 198.7-218.4")
    for item in (run, again):
        item.add_argument("--no-clips", action="store_true")
    for item in (run, again, live):
        item.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
        item.add_argument("--profile")
        item.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    verdict = commands.add_parser("review", help="Bir aralık için insan kararı kaydeder")
    verdict.add_argument("--event", required=True)
    verdict.add_argument("--decision", choices=tuple(DECISIONS), required=True)
    verdict.add_argument("--reviewer", required=True)
    verdict.add_argument("--note", default="")
    others = [
        commands.add_parser("stop", help="Çalışan işi güvenle durdurur"),
        commands.add_parser("status", help="İş durumunu yazar"),
        commands.add_parser("list", help="Aralıkları listeler"),
        commands.add_parser("review-ui", help="İnceleme penceresini açar"),
    ]
    for item in (run, again, verdict, *others):
        item.add_argument("--job", type=Path, required=True, help="İş klasörü")
    return parser


def _dispatch(args: argparse.Namespace) -> dict | None:
    if args.command == "analyze":
        chosen = profile(args.config, args.profile)
        return analyze(args.video, args.job, chosen, device=args.device, clips=not args.no_clips, progress=show_progress)
    if args.command == "app":
        from research.long_video.web_app import open_app

        open_app(window=not args.no_window, port=args.port, device=args.device)
        return None
    if args.command == "live":
        from research.long_video.live_view import open_live

        open_live(args.video, profile(args.config, args.profile), start_s=args.start, end_s=args.end, truth=args.truth, device=args.device)
        return None
    if args.command == "finalize":
        result = finalize(args.job, profile(args.config, args.profile), device=args.device, clips=not args.no_clips)
        return {"status": "COMPLETED", "event_count": result["event_count"], "suggested_review_s": result["suggested_review_s"]}
    if args.command == "stop":
        request_stop(args.job)
        return {"status": "STOP_REQUESTED"}
    if args.command == "status":
        state = read_json(args.job / "job.json")
        keys = ("status", "analyzed_until_s", "sessions", "corrupt_packets", "timestamp_resets", "error", "updated_at")
        return {**{key: state.get(key) for key in keys}, "duration_s": state["source"]["duration_s"]}
    if args.command == "review":
        return decide(args.job, args.event, args.decision, args.reviewer, args.note)
    if args.command == "review-ui":
        from research.long_video.review_ui import open_window

        open_window(args.job)
        return None
    for row in reviewed_events(args.job):
        print(f"{row['event_id']}  {row['start']} - {row['end']}  skor {row['score']:.3f}  {row['review_status']}")
    print(read_json(args.job / "events.json")["disclaimer"])
    return None


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = _parser().parse_args(argv)
    try:
        output = _dispatch(args)
    except (JobError, VideoError, FileNotFoundError) as exc:
        print(f"Hata: {exc}", file=sys.stderr)
        return 2
    if output is not None:
        print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
