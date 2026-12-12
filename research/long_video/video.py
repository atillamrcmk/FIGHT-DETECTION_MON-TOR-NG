"""Uzun videoyu parça parça okur. Dosyanın tamamı belleğe alınmaz, kaynağa yazılmaz.

Zaman, kare numarası ile kare hızının çarpımı değildir. Her karenin kendi sunum
zamanı (PTS) kullanılır. Böylece değişken kare hızı ve kayıt boşlukları kaymaz.
"""

from __future__ import annotations

from collections import deque
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Iterator

import av
import cv2
import numpy as np

from research.evaluation.locks import sha256_bytes


SUPPORTED = {".mp4", ".avi", ".mkv", ".mpg"}
# DVR kayıtlarında zaman damgası sıfırlanabilir. Bu kadar geriye atlama sıfırlama sayılır.
RESET_SECONDS = 1.0


class VideoError(RuntimeError):
    pass


@dataclass
class SourceInfo:
    path: str
    name: str
    sha256: str
    size_bytes: int
    modified_ns: int
    container: str
    codec: str
    width: int
    height: int
    fps: float
    duration_s: float | None

    def to_dict(self) -> dict:
        return asdict(self)


def probe(path: Path) -> SourceInfo:
    path = Path(path)
    if not path.is_file():
        raise VideoError(f"Video bulunamadı: {path}")
    if path.suffix.lower() not in SUPPORTED:
        raise VideoError(f"Desteklenmeyen uzantı: {path.suffix}. Desteklenen: {', '.join(sorted(SUPPORTED))}")
    try:
        with av.open(str(path)) as container:
            if not container.streams.video:
                raise VideoError(f"Dosyada görüntü akışı yok: {path}")
            stream = container.streams.video[0]
            duration = None
            if stream.duration is not None and stream.time_base is not None:
                duration = float(stream.duration * stream.time_base)
            elif container.duration is not None:
                duration = float(container.duration / av.time_base)
            info = SourceInfo(
                path=str(path.resolve()),
                name=path.name,
                sha256="",
                size_bytes=path.stat().st_size,
                modified_ns=path.stat().st_mtime_ns,
                container=container.format.name,
                codec=stream.codec_context.name,
                width=int(stream.codec_context.width),
                height=int(stream.codec_context.height),
                fps=float(stream.average_rate or 0.0),
                duration_s=duration,
            )
    except av.error.FFmpegError as exc:
        raise VideoError(f"Video açılamadı: {path}: {exc}") from exc
    info.sha256 = sha256_bytes(path)
    return info


@dataclass
class ReadStats:
    frames_decoded: int = 0
    corrupt_packets: int = 0
    timestamp_resets: int = 0
    last_time_s: float = 0.0


class FrameReader:
    """Kareleri zaman sırasıyla verir. Bozuk paketi atlar ve sayar."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.stats = ReadStats()

    def frames(self, start_s: float = 0.0, *, allow_seek: bool = True) -> Iterator[tuple[float, av.VideoFrame]]:
        """Videonun ilk karesine göre saniye ve kare döndürür."""
        with av.open(str(self.path)) as container:
            stream = container.streams.video[0]
            stream.thread_type = "AUTO"
            base = self._first_pts(container, stream)
            step = 1.0 / float(stream.average_rate or 25.0)
            if start_s > 0 and allow_seek:
                target = int(base + start_s / float(stream.time_base))
                try:
                    container.seek(max(target, 0), stream=stream, backward=True)
                except av.error.FFmpegError:
                    container.seek(0)
            else:
                container.seek(0)
            offset = 0.0
            last = None
            checked = not (start_s > 0 and allow_seek)
            for packet in container.demux(stream):
                try:
                    decoded = packet.decode()
                except av.error.FFmpegError:
                    self.stats.corrupt_packets += 1
                    continue
                for frame in decoded:
                    if frame.pts is None:
                        time_s = 0.0 if last is None else last + step
                    else:
                        time_s = float((frame.pts - base) * stream.time_base) + offset
                    if not checked:
                        checked = True
                        if time_s > start_s:
                            # Kap hedefin ilerisine atladı. Atlamadan baştan okumak tek güvenli yol.
                            yield from self.frames(start_s, allow_seek=False)
                            return
                    if last is not None and time_s <= last:
                        if time_s < last - RESET_SECONDS:
                            self.stats.timestamp_resets += 1
                            offset += last + step - time_s
                            time_s = last + step
                        else:
                            continue
                    last = time_s
                    self.stats.frames_decoded += 1
                    self.stats.last_time_s = time_s
                    if time_s >= start_s:
                        yield time_s, frame

    @staticmethod
    def _first_pts(container, stream) -> int:
        if stream.start_time is not None:
            return int(stream.start_time)
        for packet in container.demux(stream):
            if packet.pts is not None:
                return int(packet.pts)
        return 0


@dataclass
class Window:
    index: int
    start_s: float
    end_s: float
    frames: list[np.ndarray] = field(default_factory=list)
    times: list[float] = field(default_factory=list)


def _rgb(frame: av.VideoFrame, max_side: int) -> np.ndarray:
    scale = min(1.0, max_side / max(frame.width, frame.height))
    if scale < 1.0:
        width = max(2, int(round(frame.width * scale)) // 2 * 2)
        height = max(2, int(round(frame.height * scale)) // 2 * 2)
        return frame.reformat(width=width, height=height, format="rgb24", interpolation="AREA").to_ndarray()
    return frame.to_ndarray(format="rgb24")


def iter_windows(
    reader: FrameReader,
    *,
    window_s: float,
    stride_s: float,
    sample_fps: float,
    max_side: int = 960,
    start_index: int = 0,
    allow_seek: bool = True,
) -> Iterator[Window]:
    """Örtüşen zaman pencereleri üretir. Bellekte en çok bir pencere boyu kare durur.

    Pencere sınırı ve örnekleme ızgarası yalnızca zaman damgasına bağlıdır. Bu
    yüzden ara noktadan devam eden iş, kesintisiz işle aynı pencereleri üretir.
    """
    buffer: deque[tuple[float, np.ndarray]] = deque()
    index = start_index
    covered_until = -1.0
    last_cell = None
    # Örnekleme hücresinin ilk karesini kaçırmamak için biraz geriden başlanır.
    begin = max(0.0, start_index * stride_s - 1.0) if start_index else 0.0
    eps = 1e-6

    def build(number: int) -> Window:
        low, high = number * stride_s, number * stride_s + window_s
        inside = [(t, f) for t, f in buffer if low - eps <= t < high - eps]
        return Window(number, low, high, [f for _t, f in inside], [t for t, _f in inside])

    for time_s, frame in reader.frames(begin, allow_seek=allow_seek):
        while time_s >= index * stride_s + window_s - eps:
            window = build(index)
            if window.frames:
                covered_until = window.times[-1]
                yield window
                index += 1
            else:
                # Kayıt boşluğu: içinde kare olmayan pencereler tek tek gezilmez.
                first = max(index + 1, int(np.floor((time_s - window_s) / stride_s)) + 1)
                index = first
            while buffer and buffer[0][0] < index * stride_s - eps:
                buffer.popleft()
        cell = int(np.floor(time_s * sample_fps + eps))
        if cell == last_cell:
            continue
        last_cell = cell
        if time_s >= index * stride_s - eps:
            buffer.append((time_s, _rgb(frame, max_side)))
    while buffer:
        window = build(index)
        if not window.frames or window.times[-1] <= covered_until + eps:
            break
        covered_until = window.times[-1]
        yield window
        index += 1


def motion_boxes(frames: list[np.ndarray], count: int = 1, *, side_ratio: float = 0.5) -> list[tuple[int, int, int, int]]:
    """Penceredeki hareketin yoğunlaştığı kare alanları güçlüden zayıfa bulur.

    Geniş açılı kamerada insan küçük kalır. Kırpma, kişiyi tanımak için değil
    hareketi ağ girişinde daha büyük göstermek içindir. Hareket yoksa tüm kare döner.
    İkinci alan, birincinin hareketi silindikten sonra aranır.
    """
    height, width = frames[0].shape[:2]
    whole = (0, 0, width, height)
    if len(frames) < 2:
        return [whole] * count
    scale = 160.0 / width
    small = [
        cv2.GaussianBlur(
            cv2.cvtColor(cv2.resize(f, (160, max(8, int(round(height * scale)))), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY),
            (3, 3),
            0,
        ).astype(np.float32)
        for f in frames
    ]
    energy = np.zeros_like(small[0])
    for left, right in zip(small, small[1:]):
        energy += np.maximum(np.abs(right - left) - 8.0, 0.0)
    side_small = max(8, int(round(min(small[0].shape) * side_ratio)))
    side = int(round(side_small / scale))
    boxes = []
    for _ in range(count):
        if float(energy.sum()) < 1.0:
            boxes.append(whole)
            continue
        density = cv2.boxFilter(energy, -1, (side_small, side_small), normalize=False, borderType=cv2.BORDER_CONSTANT)
        row, column = np.unravel_index(int(np.argmax(density)), density.shape)
        left = int(np.clip(round(column / scale) - side // 2, 0, max(0, width - side)))
        top = int(np.clip(round(row / scale) - side // 2, 0, max(0, height - side)))
        box = (left, top, min(width, left + side), min(height, top + side))
        boxes.append(box)
        x0, y0, x1, y1 = (int(round(value * scale)) for value in box)
        energy[y0:y1, x0:x1] = 0.0
    return boxes


def motion_box(frames: list[np.ndarray], *, side_ratio: float = 0.5) -> tuple[int, int, int, int]:
    """En güçlü hareket alanı."""
    return motion_boxes(frames, 1, side_ratio=side_ratio)[0]
