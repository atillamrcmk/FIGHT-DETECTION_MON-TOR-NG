from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from app.incident_analysis.domain.enums import VideoHealth

ALLOWED_EXTENSIONS = {".mp4", ".avi", ".mkv", ".mov"}


@dataclass
class ProbeResult:
    health: str
    health_detail: str
    sha256: str
    container: str
    codec: str
    fps: float
    fps_is_fallback: bool
    width: int
    height: int
    frame_count: int
    duration_ms: int
    start_time_iso: str | None
    time_basis: str


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def probe_video(path: Path) -> ProbeResult:
    path = Path(path)
    suffix = path.suffix.lower()
    container = suffix.lstrip(".") or "unknown"
    if not path.is_file():
        return _empty(VideoHealth.MISSING.value, "Dosya bulunamadı.", container)
    digest = sha256_file(path)
    if suffix not in ALLOWED_EXTENSIONS:
        return _empty(
            VideoHealth.UNSUPPORTED.value,
            f"Uzantı destek listesinde değil: {suffix}",
            container,
            digest,
        )
    try:
        import cv2
    except ImportError as exc:
        raise RuntimeError("OpenCV kurulu değil. Video incelenemedi.") from exc

    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        capture.release()
        capture = cv2.VideoCapture(str(path), cv2.CAP_FFMPEG)
    if not capture.isOpened():
        capture.release()
        return _empty(VideoHealth.CORRUPT.value, "Çözücü dosyayı açamadı.", container, digest)
    ok, frame = capture.read()
    if not ok or frame is None:
        capture.release()
        return _empty(VideoHealth.CORRUPT.value, "İlk kare okunamadı.", container, digest)

    fps_raw = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or frame.shape[1])
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or frame.shape[0])
    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    fourcc = int(capture.get(cv2.CAP_PROP_FOURCC) or 0)
    capture.release()
    codec = "".join(chr((fourcc >> (8 * index)) & 0xFF) for index in range(4))
    codec = "".join(ch if 32 <= ord(ch) < 127 else "" for ch in codec).strip() or "unknown"

    notes: list[str] = []
    health = VideoHealth.OK.value
    fps_is_fallback = False
    fps = fps_raw
    if fps != fps or fps < 1.0:
        fps = 25.0
        fps_is_fallback = True
        health = VideoHealth.METADATA_INCOMPLETE.value
        notes.append("FPS metadata eksik. Yedek değer 25 fps olarak kaydedildi. Bu değer ölçülmüş kare hızı değildir.")
    if frame_count <= 0:
        health = VideoHealth.METADATA_INCOMPLETE.value
        notes.append("Kare sayısı metadata içinde yok.")
        duration_ms = 0
    else:
        duration_ms = int(round(frame_count * 1000.0 / fps))
    if width <= 0 or height <= 0:
        health = VideoHealth.CORRUPT.value
        notes.append("Çözünürlük okunamadı.")
    return ProbeResult(
        health=health,
        health_detail=" ".join(notes),
        sha256=digest,
        container=container,
        codec=codec,
        fps=float(fps),
        fps_is_fallback=fps_is_fallback,
        width=width,
        height=height,
        frame_count=max(0, frame_count),
        duration_ms=duration_ms,
        start_time_iso=read_creation_time(path),
        time_basis="nominal_fps" if fps_is_fallback else "container_metadata",
    )


def read_creation_time(path: Path) -> str | None:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    try:
        completed = subprocess.run(
            [
                ffprobe,
                "-v",
                "error",
                "-show_entries",
                "format_tags=creation_time",
                "-of",
                "json",
                str(path),
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0 or not completed.stdout.strip():
        return None
    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError:
        return None
    value = (payload.get("format") or {}).get("tags", {}).get("creation_time")
    if not value:
        return None
    return str(value)


def _empty(health: str, detail: str, container: str, digest: str = "") -> ProbeResult:
    return ProbeResult(
        health=health,
        health_detail=detail,
        sha256=digest,
        container=container,
        codec="",
        fps=0.0,
        fps_is_fallback=False,
        width=0,
        height=0,
        frame_count=0,
        duration_ms=0,
        start_time_iso=None,
        time_basis="unavailable",
    )
