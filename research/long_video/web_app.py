"""React arayüzünün yerel sunucusu.

Yalnızca 127.0.0.1 üzerinde dinler ve dışarı bağlantı kurmaz. Analiz, klip ve karar
kayıtları komut satırıyla aynı işlevlerden gelir; burada ikinci bir analiz yolu yoktur.
"""

from __future__ import annotations

import base64
import csv
import json
import mimetypes
import os
import queue
import re
import secrets
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import av
import cv2
import numpy as np

from research.long_video.events import smooth
from research.long_video.job import DISCLAIMER, JobError, extract, finalize, read_json, request_stop
from research.long_video.live_view import live_steps
from research.long_video.models import load_extractor, load_head, pick_device, score_windows
from research.long_video.review import decide, reviewed_events
from research.long_video.video import SUPPORTED, VideoError


ROOT = Path(__file__).resolve().parents[2]
DIST = Path(__file__).resolve().parent / "web" / "dist"
RESULTS = ROOT / "research/results/LONG-VIDEO"
CONFIG = ROOT / "research/configs/long_video.json"
PROFILES = {"dengeli": "slowfast_r50_dengeli", "hassas": "slowfast_r50_tarama"}
COOKIE = "kavga_oturum"
CURVE_POINTS = 1200
MAX_BODY = 64_000
PORT = 8765  # Sabit kapı: pencere, incelemecinin adını sonraki açılışta hatırlar.


class NotFound(JobError):
    pass


def jpeg(image: np.ndarray, quality: int = 82) -> bytes:
    """RGB kareyi JPEG yapar."""
    done, data = cv2.imencode(".jpg", cv2.cvtColor(image, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not done:
        raise VideoError("Kare kodlanamadı.")
    return data.tobytes()


def data_url(image: np.ndarray) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(jpeg(image)).decode("ascii")


def number(value: float) -> float | None:
    return round(float(value), 4) if np.isfinite(value) else None


def quick_duration(path: Path) -> float | None:
    with av.open(str(path)) as container:
        return float(container.duration / av.time_base) if container.duration else None


class Watched:
    """Analizi değiştirmeden izler: modelden geçen her pencerenin skorunu ve son kareyi tutar."""

    def __init__(self, extractor, head, scorer: dict, after_batch) -> None:
        self._inner, self._head, self._scorer = extractor, head, scorer
        self._after_batch = after_batch
        self._order: queue.Queue = queue.Queue()
        self.points: list[tuple[float, float]] = []
        self.preview: bytes | None = None
        self.analyzed_s = 0.0

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def prepare(self, window):
        self._order.put((window.start_s, window.end_s, window.frames[-1]))
        return self._inner.prepare(window)

    def infer(self, batch):
        features = self._inner.infer(batch)
        valid = np.ones(len(features), dtype=bool)
        scores = score_windows(features, valid, list(self._inner.views), self._scorer.get("view", "full"), self._head)
        for score in scores:
            start, self.analyzed_s, frame = self._order.get()
            self.points.append((start, float(score)))
        self.preview = jpeg(frame)
        self._after_batch()
        return features


class Engine:
    """Model bir kez yüklenir. Aynı anda tek analiz veya tek canlı izleme çalışır."""

    def __init__(self, folders: list[Path], config: Path = CONFIG, device: str = "auto", extractor=None, head=None) -> None:
        self.folders = folders
        self.config = read_json(config)
        self.device = device
        self._extractor, self._head = extractor, head
        self._load = threading.Lock()
        self._state = threading.RLock()
        self.running: dict | None = None
        self.live: dict | None = None

    # --- model ve kayıtlar ---------------------------------------------
    def tools(self, config: dict):
        with self._load:
            chosen = pick_device(self.device)
            if self._extractor is None:
                self._extractor = load_extractor(config, chosen)
            return self._extractor, self._head or load_head(config["scorer"], chosen)

    def profile(self, name: str) -> dict:
        if name not in PROFILES:
            raise JobError("Bilinmeyen tarama türü.")
        return self.config["profiles"][PROFILES[name]]

    def profile_of(self, folder: Path) -> str:
        for path, read in ((folder / "app.json", lambda d: d["profile"]), (folder / "events.json", lambda d: d["config"]["events"]["enter"])):
            if path.is_file():
                value = read(read_json(path))
                for name in PROFILES:
                    if value in (name, self.profile(name)["events"]["enter"]):
                        return name
        return "dengeli"

    def jobs(self) -> dict[str, Path]:
        found = {}
        for root in self.folders:
            if root.is_dir():
                for path in root.iterdir():
                    if (path / "job.json").is_file():
                        found.setdefault(path.name, path)
        return found

    def folder(self, name: str) -> Path:
        folder = self.jobs().get(name)
        if folder is None:
            raise NotFound("Kayıt bulunamadı.")
        return folder

    def summary(self, name: str, folder: Path) -> dict:
        # Windows, açık dosyanın yerine yenisinin yazılmasına izin vermez. Süren işin
        # job.json dosyası bu yüzden okunmaz; okumak analizi düşürebilirdi.
        with self._state:
            if self.running and self.running["id"] == name:
                return self.running["row"]
            return self._summary(name, folder)

    def _summary(self, name: str, folder: Path) -> dict:
        state = read_json(folder / "job.json")
        status = state["status"]
        if status in {"NEW", "RUNNING", "EXTRACTED"}:
            # Süreç kapanmış. Aynı komut kaldığı yerden sürdürür.
            status = "PAUSED"
        row = {
            "id": name,
            "video": state["source"]["name"],
            "duration_s": state.get("video_end_s") or state["source"]["duration_s"],
            "created_at": state["created_at"],
            "status": status,
            "error": state.get("error"),
            "profile": self.profile_of(folder),
            "source_exists": Path(state["source"]["path"]).is_file(),
            "event_count": None,
            "reviewed_count": None,
        }
        if status == "COMPLETED":
            events = reviewed_events(folder)
            row["event_count"] = len(events)
            row["reviewed_count"] = sum(event["review_status"] != "BEKLIYOR" for event in events)
        return row

    def overview(self) -> dict:
        rows = []
        for name, folder in self.jobs().items():
            try:
                rows.append(self.summary(name, folder))
            except (OSError, ValueError, KeyError):
                continue  # Bozuk klasör listenin geri kalanını gizlemesin.
        rows.sort(key=lambda row: row["created_at"], reverse=True)
        return {"jobs": rows, "running": self.progress(), "disclaimer": DISCLAIMER}

    def detail(self, name: str) -> dict:
        folder = self.folder(name)
        row = self.summary(name, folder)
        if row["status"] != "COMPLETED":
            return {**row, "events": [], "curve": []}
        result = read_json(folder / "events.json")
        params, step = result["config"]["events"], result["config"]["stride_s"]
        with (folder / "scores.csv").open(encoding="utf-8-sig", newline="") as handle:
            values = np.array([float(line["score"]) if line["score"] else np.nan for line in csv.DictReader(handle)])
        level = smooth(values, int(round(params["smooth_s"] / step)))
        # Uzun kayıtta noktalar seyreltilir. Her dilimin en yükseği alınır ki tepe kaybolmasın.
        size = max(1, int(np.ceil(len(level) / CURVE_POINTS)))
        points = []
        for at in range(0, len(level), size):
            part = level[at : at + size]
            points.append([round((at + len(part) / 2) * step, 2), number(np.nanmax(part)) if np.isfinite(part).any() else None])
        keys = ("event_id", "start_s", "end_s", "duration_s", "score", "review_status", "reviewer", "review_note")
        events = []
        for event in reviewed_events(folder):
            item = {key: event[key] for key in keys}
            item["clip_start_s"] = (event.get("clip") or {}).get("source_start_s")
            item["has_clip"] = (folder / "clips" / f"{event['event_id']}.mp4").is_file()
            events.append(item)
        return {
            **row,
            "events": events,
            "curve": points,
            "enter": params["enter"],
            "suggested_review_s": result["suggested_review_s"],
            "not_analyzed": result["not_analyzed"],
        }

    def clip(self, name: str, event_id: str) -> Path:
        path = self.folder(name) / "clips" / f"{event_id}.mp4"
        if not re.fullmatch(r"ARALIK-\d{10}-\d{10}", event_id) or not path.is_file():
            raise NotFound("Klip bulunamadı.")
        return path

    def thumbnail(self, name: str, event_id: str) -> bytes:
        capture = cv2.VideoCapture(str(self.clip(name, event_id)))
        try:
            capture.set(cv2.CAP_PROP_POS_FRAMES, capture.get(cv2.CAP_PROP_FRAME_COUNT) // 2)
            good, frame = capture.read()
        finally:
            capture.release()
        if not good:
            raise NotFound("Klip karesi okunamadı.")
        height, width = frame.shape[:2]
        small = cv2.resize(frame, (240, max(2, int(240 * height / width))), interpolation=cv2.INTER_AREA)
        return jpeg(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))

    # --- analiz ---------------------------------------------------------
    def start(self, source: Path, profile: str) -> str:
        """Yeni analiz açar. Aynı video aynı ayarla varsa yeniden taramaz, o kaydı döndürür."""
        self._require_idle()
        source = Path(source)
        if not source.is_file() or source.suffix.lower() not in SUPPORTED:
            raise JobError(f"Bu dosya açılamıyor. Desteklenen türler: {', '.join(sorted(SUPPORTED))}")
        self.profile(profile)
        stat = source.stat()
        for name, folder in self.jobs().items():
            known = read_json(folder / "job.json")["source"]
            same = Path(known["path"]) == source.resolve() and known["size_bytes"] == stat.st_size and known["modified_ns"] == stat.st_mtime_ns
            if same and self.profile_of(folder) == profile:
                if self.summary(name, folder)["status"] in {"PAUSED", "FAILED"}:
                    self.resume(name)
                return name
        slug = re.sub(r"[^\w-]+", "_", source.stem)[:40].strip("_") or "video"
        name = f"{slug}_{datetime.now():%Y%m%d_%H%M%S}"
        self._run(name, self.folders[0] / name, source, profile)
        return name

    def resume(self, name: str) -> None:
        self._require_idle()
        folder = self.folder(name)
        source = Path(read_json(folder / "job.json")["source"]["path"])
        if not source.is_file():
            raise JobError("Kaynak video yerinde değil. Dosyayı eski yerine koyup yeniden deneyin.")
        self._run(name, folder, source, self.profile_of(folder))

    def _require_idle(self) -> None:
        if self.running:
            raise JobError("Başka bir analiz sürüyor. Önce onu durdurun veya bitmesini bekleyin.")

    def _run(self, name: str, folder: Path, source: Path, profile: str) -> None:
        duration, resumed, created = quick_duration(source), 0.0, datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._state:
            self._require_idle()
            if (folder / "job.json").is_file():
                state = read_json(folder / "job.json")
                resumed, created = state["analyzed_until_s"], state["created_at"]
            row = {
                "id": name, "video": source.name, "duration_s": duration, "created_at": created, "status": "RUNNING", "error": None,
                "profile": profile, "source_exists": True, "event_count": None, "reviewed_count": None,
            }
            current = {"id": name, "folder": folder, "row": row, "resumed": resumed, "stage": "MODEL", "watch": None, "stopping": False}
            self.running, self.failed = current, None
        self.stop_live()

        def nudge() -> None:
            if current["stopping"]:
                request_stop(folder)

        def work() -> None:
            try:
                folder.mkdir(parents=True, exist_ok=True)
                (folder / "app.json").write_text(json.dumps({"profile": profile}), encoding="utf-8")
                config = self.profile(profile)
                extractor, head = self.tools(config)
                current["watch"] = Watched(extractor, head, config["scorer"], nudge)
                current["stage"] = "TARAMA"
                state = extract(source, folder, config, device=self.device, extractor=current["watch"])
                if state["status"] != "PAUSED":
                    current["stage"] = "KLIP"
                    finalize(folder, config, device=self.device, head=self._head)
            except Exception as exc:  # Arayüzde gösterilir; sunucu ayakta kalır.
                self.failed = {"id": name, "message": str(exc)}
            finally:
                with self._state:
                    self.running = None

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()

    failed: dict | None = None
    worker: threading.Thread | None = None

    def progress(self) -> dict | None:
        current = self.running
        if current is None:
            return None
        watch = current["watch"]
        done = max(current["resumed"], watch.analyzed_s if watch else 0.0)
        points = list(watch.points) if watch else []
        size = max(1, int(np.ceil(len(points) / CURVE_POINTS)))
        return {
            "id": current["id"],
            "video": current["row"]["video"],
            "stage": current["stage"],
            "stopping": current["stopping"],
            "analyzed_s": done,
            "duration_s": current["row"]["duration_s"],
            "curve": [[points[i][0] + 1.0, number(max(p[1] for p in points[i : i + size]))] for i in range(0, len(points), size)],
            "has_preview": bool(watch and watch.preview),
        }

    def stop(self) -> None:
        current = self.running
        if current is None:
            return
        current["stopping"] = True  # Tarama, sıradaki küçük parçadan sonra durur.

    # --- canlı izleme ---------------------------------------------------
    def start_live(self, name: str, start_s: float, end_s: float) -> dict:
        folder = self.folder(name)
        if self.running:
            raise JobError("Analiz sürerken adım adım izleme açılamaz.")
        source = Path(read_json(folder / "job.json")["source"]["path"])
        if not source.is_file():
            raise JobError("Kaynak video yerinde değil.")
        config = self.profile(self.profile_of(folder))
        self.stop_live()
        session = {"id": secrets.token_hex(8), "sink": queue.Queue(maxsize=3), "halt": threading.Event()}
        self.live = session

        def put(item) -> bool:
            while not session["halt"].is_set():
                try:
                    session["sink"].put(item, timeout=0.2)
                    return True
                except queue.Full:
                    continue
            return False

        def work() -> None:
            try:
                extractor, head = self.tools(config)
                first = True
                for step in live_steps(source, config, start_s=start_s, end_s=end_s, device=self.device, extractor=extractor, head=head):
                    if not put(self._live_payload(step, extractor.stride_s, first)):
                        return
                    first = False
                put({"kind": "end"})
            except Exception as exc:
                put({"kind": "error", "message": str(exc)})

        threading.Thread(target=work, daemon=True).start()
        params = config["events"]
        return {"session": session["id"], "enter": params["enter"], "leave": params["enter"] * params["exit_ratio"]}

    @staticmethod
    def _live_payload(step, stride: float, first: bool) -> dict:
        height, width = step.frames[0].shape[:2]
        left, top, right, bottom = step.box
        fresh = [i for i, t in enumerate(step.times) if first or t >= step.end_s - stride - 1e-6]
        picks = np.linspace(0, len(step.seen) - 1, 6).round().astype(int)
        return {
            "kind": "step",
            "start_s": step.start_s,
            "end_s": step.end_s,
            "frames": [{"t": round(step.times[i], 3), "src": data_url(step.frames[i])} for i in fresh],
            "box": [left / width, top / height, (right - left) / width, (bottom - top) / height],
            "seen": [data_url(cv2.resize(step.seen[i], (128, 128), interpolation=cv2.INTER_AREA)) for i in picks],
            "score": number(step.score),
            "level": number(step.curve[-1]),
            "curve": [[(i + 0.5) * stride, number(v)] for i, v in enumerate(step.curve) if np.isfinite(v)],
            "events": [[event["start_s"], event["end_s"]] for event in step.events],
            "active": any(event["end_s"] >= step.end_s - stride for event in step.events),
        }

    def next_live(self, session: str, timeout: float = 10.0) -> dict:
        current = self.live
        if current is None or current["id"] != session:
            return {"kind": "end"}
        try:
            return current["sink"].get(timeout=timeout)
        except queue.Empty:
            return {"kind": "wait"}

    def stop_live(self) -> None:
        if self.live:
            self.live["halt"].set()
            self.live = None


def pick_video() -> str | None:
    """Windows dosya seçme penceresi. Tk ana iş parçacığı istediği için ayrı süreçte açılır."""
    kinds = " ".join(f"*{suffix}" for suffix in sorted(SUPPORTED))
    code = (
        "import tkinter as tk; from tkinter import filedialog; import sys;"
        "r = tk.Tk(); r.withdraw(); r.attributes('-topmost', True);"
        f"p = filedialog.askopenfilename(parent=r, title='Video se\\u00e7in', filetypes=[('Video', '{kinds}')]);"
        "sys.stdout.buffer.write(p.encode('utf-8'))"
    )
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, creationflags=flags, check=False)
    return done.stdout.decode("utf-8") or None


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server: "AppServer"

    def log_message(self, *_args) -> None:
        pass

    # --- yanıtlar -------------------------------------------------------
    def _send(self, body: bytes, kind: str, status: int = 200, extra: dict | None = None) -> None:
        self.send_response(status)
        headers = {"Content-Type": kind, "Content-Length": str(len(body)), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
        for key, value in {**headers, **(extra or {})}.items():
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, data, status: int = 200) -> None:
        self._send(json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", status)

    def _file(self, path: Path) -> None:
        """Videoda ileri geri sarmak için bayt aralığını destekler."""
        size = path.stat().st_size
        low, high, status = 0, size - 1, 200
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        if match and any(match.groups()):
            first, last = match.groups()
            low = int(first) if first else max(0, size - int(last))
            high = min(int(last), size - 1) if first and last else size - 1
            if low > high:
                self._send(b"", "text/plain", HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE, {"Content-Range": f"bytes */{size}"})
                return
            status = 206
        self.send_response(status)
        self.send_header("Content-Type", mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(high - low + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-store")
        if status == 206:
            self.send_header("Content-Range", f"bytes {low}-{high}/{size}")
        self.end_headers()
        with path.open("rb") as handle:
            handle.seek(low)
            left = high - low + 1
            while left > 0:
                part = handle.read(min(left, 262_144))
                if not part:
                    break
                self.wfile.write(part)
                left -= len(part)

    # --- güvenlik -------------------------------------------------------
    def _allowed(self) -> bool:
        """Başka bir web sitesinin veya programın bu sunucuyu kullanmasını engeller."""
        host = f"127.0.0.1:{self.server.server_port}"
        if self.headers.get("Host") != host:
            return False
        if self.headers.get("Origin") not in (None, f"http://{host}"):
            return False
        cookie = SimpleCookie(self.headers.get("Cookie", "")).get(COOKIE)
        return cookie is not None and secrets.compare_digest(cookie.value, self.server.token)

    def _route(self, method: str) -> None:
        url = urlsplit(self.path)
        self.server.last_request = time.monotonic()
        try:
            if method == "GET" and url.path == "/giris":
                given = parse_qs(url.query).get("anahtar", [""])[0]
                if secrets.compare_digest(given.encode(), self.server.token.encode()):
                    cookie = f"{COOKIE}={self.server.token}; HttpOnly; SameSite=Strict; Path=/"
                    self._send(b"", "text/plain", HTTPStatus.SEE_OTHER, {"Location": "/", "Set-Cookie": cookie})
                    return
            if not self._allowed():
                self._json({"error": "Bu sayfa yalnızca uygulama penceresinden açılır."}, HTTPStatus.FORBIDDEN)
                return
            body = {}
            if method == "POST":
                length = int(self.headers.get("Content-Length") or 0)
                if length > MAX_BODY or not self.headers.get("Content-Type", "").startswith("application/json"):
                    self.close_connection = True
                    self._json({"error": "Geçersiz istek."}, HTTPStatus.BAD_REQUEST)
                    return
                body = json.loads(self.rfile.read(length) or b"{}")
            self._dispatch(method, [unquote(part) for part in url.path.split("/") if part], body)
        except NotFound as exc:
            self._json({"error": str(exc)}, HTTPStatus.NOT_FOUND)
        except (JobError, VideoError, FileNotFoundError) as exc:
            self._json({"error": str(exc)}, HTTPStatus.CONFLICT)
        except (KeyError, TypeError, ValueError):
            self._json({"error": "Geçersiz istek."}, HTTPStatus.BAD_REQUEST)
        except (BrokenPipeError, ConnectionError):
            self.close_connection = True

    def _dispatch(self, method: str, path: list[str], body: dict) -> None:
        engine = self.server.engine
        match (method, *path):
            case ("GET", "api", "overview"):
                self._json({**engine.overview(), "failed": engine.failed})
            case ("GET", "api", "preview"):
                watch = engine.running and engine.running["watch"]
                if not watch or not watch.preview:
                    raise NotFound("Önizleme yok.")
                self._send(watch.preview, "image/jpeg")
            case ("POST", "api", "pick"):
                self._json({"path": self.server.pick()})
            case ("POST", "api", "analyze"):
                self._json({"id": engine.start(Path(body["path"]), body["profile"])})
            case ("POST", "api", "stop"):
                engine.stop()
                self._json({})
            case ("GET", "api", "jobs", name):
                self._json(engine.detail(name))
            case ("POST", "api", "jobs", name, "resume"):
                engine.resume(name)
                self._json({})
            case ("POST", "api", "jobs", name, "open"):
                os.startfile(engine.folder(name))  # type: ignore[attr-defined]
                self._json({})
            case ("POST", "api", "jobs", name, "review"):
                with self.server.review_lock:
                    decide(engine.folder(name), body["event_id"], body["decision"], body["reviewer"], body.get("note", ""))
                self._json(engine.detail(name))
            case ("POST", "api", "jobs", name, "live"):
                self._json(engine.start_live(name, max(0.0, float(body["start_s"])), float(body["end_s"])))
            case ("GET", "api", "live", session):
                self._json(engine.next_live(session))
            case ("POST", "api", "live", "stop"):
                engine.stop_live()
                self._json({})
            case ("GET", "media", name, file) if file.endswith(".mp4"):
                self._file(engine.clip(name, file[:-4]))
            case ("GET", "media", name, file) if file.endswith(".jpg"):
                self._send(engine.thumbnail(name, file[:-4]), "image/jpeg")
            case ("GET", *rest) if not rest or rest[0] == "assets":
                target = DIST.joinpath(*(rest or ["index.html"])).resolve()
                if not target.is_relative_to(DIST) or not target.is_file():
                    raise NotFound("Sayfa bulunamadı. Arayüz derlenmemiş olabilir: research/long_video/web")
                self._file(target)
            case _:
                raise NotFound("Sayfa bulunamadı.")

    def do_GET(self) -> None:
        self._route("GET")

    def do_POST(self) -> None:
        self._route("POST")


class AppServer(ThreadingHTTPServer):
    daemon_threads = True
    # Windows'ta açık kalırsa iki uygulama aynı kapıyı paylaşabilir.
    allow_reuse_address = os.name != "nt"

    def __init__(self, engine: Engine, port: int = 0, pick=pick_video) -> None:
        super().__init__(("127.0.0.1", port), Handler)
        self.engine, self.pick = engine, pick
        self.token = secrets.token_urlsafe(24)
        self.review_lock = threading.Lock()
        self.last_request = time.monotonic()

    @property
    def entry(self) -> str:
        return f"http://127.0.0.1:{self.server_port}/giris?anahtar={self.token}"

    def handle_error(self, request, client_address) -> None:
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


def window_program() -> Path | None:
    for base in ("ProgramFiles(x86)", "ProgramFiles"):
        for tail in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe"):
            path = Path(os.environ.get(base, "")) / tail
            if path.is_file():
                return path
    return None


def open_app(*, window: bool = True, port: int = PORT, device: str = "auto") -> None:
    mimetypes.add_type("text/javascript", ".js")  # Windows kayıt defteri bu türü bozabiliyor.
    engine = Engine([RESULTS / "app", RESULTS / "demo"], device=device)
    try:
        server = AppServer(engine, port)
    except OSError as exc:
        raise JobError(f"Uygulama zaten açık görünüyor (kapı {port} dolu). Açık pencereyi kullanın veya --port ile başka kapı verin.") from exc
    threading.Thread(target=server.serve_forever, daemon=True).start()
    program = window_program() if window else None
    try:
        if program is None:
            print(f"Tarayıcıda açın: {server.entry}\nKapatmak için Ctrl+C.", flush=True)
            threading.Event().wait()
        else:
            print("Uygulama açıldı. Pencereyi kapatınca program da kapanır.", flush=True)
            # Ayrı tarayıcı profili: pencere kapanınca süreç biter, kişisel tarayıcıya karışmaz.
            options = ["--no-first-run", "--no-default-browser-check", "--disable-background-mode", "--disable-background-networking", "--disable-extensions", "--disable-sync"]
            began = time.monotonic()
            subprocess.run([program, f"--app={server.entry}", f"--user-data-dir={RESULTS / 'app_window'}", "--window-size=1360,900", *options], check=False)
            if time.monotonic() - began < 5:
                # Pencere, açık kalmış eski bir tarayıcı sürecine devredildi. İstek kesilince kapanır.
                while time.monotonic() - server.last_request < 75:
                    time.sleep(2)
    except KeyboardInterrupt:
        pass
    finally:
        engine.stop_live()
        engine.stop()  # Yarım kalan analiz sonraki açılışta sürdürülür.
        if engine.worker:
            engine.worker.join(timeout=60)
        server.shutdown()
