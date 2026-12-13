"""Analizi adım adım gösteren pencere.

Önceden hesaplanmış sonuç oynatılmaz. Her saniye için aynı okuyucu, aynı model ve
aynı eşikler çalışır; ekrandaki skor o anda üretilir. Dosyaya hiçbir şey yazılmaz.
"""

from __future__ import annotations

import queue
import threading
import time
import tkinter as tk
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageTk

from research.long_video.events import EventParams, clock, detect, smooth, timeline
from research.long_video.job import JobError, assert_source_allowed
from research.long_video.models import load_extractor, load_head, pick_device, score_windows
from research.long_video.video import FrameReader, iter_windows, motion_box, probe


BACK, PANEL, LINE = "#0f1419", "#1a2129", "#2c3742"
TEXT, MUTED = "#e6edf3", "#8b98a5"
CALM, ALERT, TRUTH = "#4aa8ff", "#ff5c5c", "#3fb950"
SCREEN = (820, 520)
CHART = (1216, 170)


@dataclass
class Step:
    """Bir pencerenin analizi ve o ana kadarki bütün karar."""

    start_s: float
    end_s: float
    frames: list[np.ndarray]
    times: list[float]
    box: tuple[int, int, int, int]
    seen: np.ndarray
    score: float
    curve: np.ndarray = field(repr=False)
    events: list[dict]
    infer_ms: float


def live_steps(source: Path, config: dict, *, start_s: float = 0.0, end_s: float | None = None, device: str = "auto", extractor=None, head=None):
    """Pencereleri sırayla analiz eder. Normal analizle aynı işlevleri kullanır."""
    assert_source_allowed(source)
    chosen = pick_device(device)
    extractor = extractor or load_extractor(config, chosen)
    head = head or load_head(config["scorer"], chosen)
    view = config["scorer"].get("view", "full")
    params = EventParams(**config["events"])
    step = extractor.stride_s
    fps = probe(source).fps or extractor.sample_fps
    expected = extractor.window_s * min(extractor.sample_fps, fps)
    starts, ends, scores = [], [], []
    windows = iter_windows(
        FrameReader(source),
        window_s=extractor.window_s,
        stride_s=step,
        sample_fps=extractor.sample_fps,
        start_index=int(start_s // step),
    )
    for window in windows:
        if end_s is not None and window.end_s > end_s + 1e-6:
            return
        began = time.perf_counter()
        ready = extractor.prepare(window)
        features = extractor.infer(ready[None])
        valid = np.array([len(window.frames) >= max(1.0, 0.25 * expected)])
        score = float(score_windows(features, valid, list(extractor.views), view, head)[0])
        elapsed = (time.perf_counter() - began) * 1000
        starts.append(window.start_s)
        ends.append(window.end_s)
        scores.append(score)
        _times, values = timeline(np.array(starts), np.array(ends), np.array(scores), step)
        yield Step(
            window.start_s,
            window.end_s,
            window.frames,
            window.times,
            motion_box(window.frames),
            ready[extractor.views.index("roi") if "roi" in extractor.views else 0],
            score,
            smooth(values, int(round(params.smooth_s / step))),
            detect(values, step, params, duration_s=window.end_s),
            elapsed,
        )


class LiveWindow(tk.Tk):
    def __init__(self, source: Path, config: dict, *, start_s: float, end_s: float | None, truth: list[tuple[float, float]], device: str) -> None:
        super().__init__()
        self.title("Canlı analiz")
        self.configure(bg=BACK)
        self.resizable(False, False)
        self.source, self.config_, self.device = Path(source), config, device
        self.enter = config["events"]["enter"]
        self.step_s = config["stride_s"]
        self.start_s = start_s
        duration = probe(self.source).duration_s
        self.end_s = min(end_s, duration) if end_s and duration else end_s or duration or start_s + 60
        self.truth = truth
        self.paused = False
        self.halt = threading.Event()
        self.sink: queue.Queue = queue.Queue(maxsize=4)
        self.current: Step | None = None
        self._build()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.restart()

    # --- yerleşim -------------------------------------------------------
    def _label(self, parent, text="", size=10, color=TEXT, bold=False, **options) -> tk.Label:
        font = ("Segoe UI", size, "bold" if bold else "normal")
        return tk.Label(parent, text=text, font=font, fg=color, bg=parent["bg"], anchor="w", justify="left", **options)

    def _build(self) -> None:
        top = tk.Frame(self, bg=BACK)
        top.pack(fill="x", padx=16, pady=(12, 8))
        self._label(top, f"{self.source.name}", 13, bold=True).pack(side="left")
        self.position = self._label(top, "", 11, MUTED)
        self.position.pack(side="left", padx=12)
        for text, command in (("Baştan oynat", self.restart), ("Duraklat / Sürdür", self.toggle)):
            tk.Button(top, text=text, command=command, font=("Segoe UI", 10), fg=TEXT, bg=PANEL, activebackground=LINE,
                      activeforeground=TEXT, relief="flat", padx=12, pady=4).pack(side="right", padx=(8, 0))

        middle = tk.Frame(self, bg=BACK)
        middle.pack(padx=16)
        blank = ImageTk.PhotoImage(Image.new("RGB", SCREEN, BACK))
        self.screen = tk.Label(middle, image=blank, bg=BACK, bd=0)
        self.screen.image = blank
        self.screen.pack(side="left")

        side = tk.Frame(middle, bg=PANEL, width=380, height=SCREEN[1])
        side.pack(side="left", padx=(16, 0))
        side.pack_propagate(False)
        inner = tk.Frame(side, bg=PANEL)
        inner.pack(fill="both", expand=True, padx=16, pady=12)
        self.verdict = self._label(inner, "Model yükleniyor…", 17, MUTED, bold=True)
        self.verdict.pack(anchor="w")
        self.number = self._label(inner, "", 11, MUTED, wraplength=345)
        self.number.pack(anchor="w", pady=(2, 10))
        self._label(inner, "1. En hareketli bölge (turuncu kutu)", 10, bold=True).pack(anchor="w")
        self._label(inner, "Model bu bölgeyi büyütür ve 2 saniyeyi birlikte izler:", 9, MUTED).pack(anchor="w")
        self.tiles = tk.Label(inner, bg=PANEL, bd=0)
        self.tiles.pack(anchor="w", pady=(4, 10))
        self._label(inner, "2. Bu 2 saniyenin ham skoru", 10, bold=True).pack(anchor="w")
        self.bar = tk.Canvas(inner, width=345, height=22, bg=BACK, highlightthickness=0)
        self.bar.pack(anchor="w", pady=(4, 10))
        self._label(inner, "3. Karar", 10, bold=True).pack(anchor="w")
        self.reason = self._label(inner, "", 9, MUTED, wraplength=345)
        self.reason.pack(anchor="w")

        self.chart = tk.Canvas(self, width=CHART[0], height=CHART[1], bg=PANEL, highlightthickness=0)
        self.chart.pack(padx=16, pady=(12, 4))
        self._label(self, "Skor, görüntünün kavgaya ne kadar benzetildiğidir; doğru olma yüzdesi değildir. Son karar insanındır.", 9, MUTED).pack(
            anchor="w", padx=16, pady=(0, 10)
        )

    # --- analiz ---------------------------------------------------------
    def restart(self) -> None:
        self.halt.set()
        self.halt = threading.Event()
        self.sink = queue.Queue(maxsize=4)
        self.paused = False
        self.verdict.configure(text="Model yükleniyor…", fg=MUTED)
        threading.Thread(target=self._work, args=(self.sink, self.halt), daemon=True).start()
        self.run_id = object()
        self._next(self.run_id)

    def _work(self, sink: queue.Queue, halt: threading.Event) -> None:
        def put(item) -> bool:
            while not halt.is_set():
                try:
                    sink.put(item, timeout=0.2)
                    return True
                except queue.Full:
                    continue
            return False

        try:
            for step in live_steps(self.source, self.config_, start_s=self.start_s, end_s=self.end_s, device=self.device):
                if not put(step):
                    return
            put(None)
        except Exception as exc:  # Hata pencerede gösterilir.
            put(exc)

    def _next(self, run) -> None:
        if run is not self.run_id:
            return
        try:
            item = self.sink.get_nowait() if not self.paused else "wait"
        except queue.Empty:
            item = "wait"
        if item == "wait":
            self.after(40, self._next, run)
        elif isinstance(item, Exception):
            self.verdict.configure(text="Analiz durdu", fg=ALERT)
            self.reason.configure(text=str(item))
        elif item is None:
            self._finish()
        else:
            first = self.current is None or item.start_s < self.current.start_s
            self.current = item
            self._show_step(item)
            # Her pencerenin yalnız yeni saniyesi oynatılır; ilkinde iki saniye birden.
            fresh = [i for i, t in enumerate(item.times) if first or t >= item.end_s - self.step_s - 1e-6]
            self._play(run, item, fresh, time.perf_counter(), item.times[fresh[0]] if fresh else 0.0)

    def _play(self, run, item: Step, left: list[int], began: float, origin: float) -> None:
        if run is not self.run_id:
            return
        if self.paused:
            self.after(60, self._play, run, item, left, time.perf_counter(), item.times[left[0]] if left else origin)
            return
        if not left:
            self._next(run)
            return
        index = left[0]
        self._draw_frame(item, index)
        rest = left[1:]
        wait = 60 if not rest else max(1, int(((item.times[rest[0]] - origin) - (time.perf_counter() - began)) * 1000))
        self.after(wait, self._play, run, item, rest, began, origin)

    # --- çizim ----------------------------------------------------------
    def _active(self, item: Step) -> bool:
        return any(event["end_s"] >= item.end_s - self.step_s for event in item.events)

    def _draw_frame(self, item: Step, index: int) -> None:
        frame = item.frames[index]
        height, width = frame.shape[:2]
        scale = min(SCREEN[0] / width, SCREEN[1] / height)
        size = (int(width * scale), int(height * scale))
        picture = cv2.resize(frame, size, interpolation=cv2.INTER_LINEAR)
        left, top, right, bottom = (int(value * scale) for value in item.box)
        cv2.rectangle(picture, (left, top), (right - 1, bottom - 1), (255, 166, 64), 2)
        if self._active(item):
            cv2.rectangle(picture, (0, 0), (size[0] - 1, size[1] - 1), (255, 92, 92), 8)
        canvas = Image.new("RGB", SCREEN, BACK)
        canvas.paste(Image.fromarray(picture), ((SCREEN[0] - size[0]) // 2, (SCREEN[1] - size[1]) // 2))
        self.screen.image = ImageTk.PhotoImage(canvas)
        self.screen.configure(image=self.screen.image)
        self.position.configure(text=f"{clock(item.times[index])[:8]}   /   {clock(self.end_s)[:8]}")

    def _show_step(self, item: Step) -> None:
        active = self._active(item)
        self.verdict.configure(text="KAVGA ŞÜPHESİ" if active else "Sakin", fg=ALERT if active else CALM)
        self.number.configure(text=f"İncelenen: {clock(item.start_s)[3:8]} – {clock(item.end_s)[3:8]}   •   model süresi {item.infer_ms:.0f} ms")
        picks = np.linspace(0, len(item.seen) - 1, 8).round().astype(int)
        small = [cv2.resize(item.seen[i], (84, 84), interpolation=cv2.INTER_AREA) for i in picks]
        sheet = np.vstack([np.hstack(small[:4]), np.hstack(small[4:])])
        self.tiles.image = ImageTk.PhotoImage(Image.fromarray(sheet))
        self.tiles.configure(image=self.tiles.image)
        self.bar.delete("all")
        score = item.score if np.isfinite(item.score) else 0.0
        self.bar.create_rectangle(0, 0, 345 * score, 22, fill=ALERT if score >= self.enter else CALM, width=0)
        self.bar.create_line(345 * self.enter, 0, 345 * self.enter, 22, fill=TEXT, dash=(3, 2))
        self.bar.create_text(8, 11, text=f"{score:.2f}", fill=TEXT, anchor="w", font=("Segoe UI", 10, "bold"))
        level = item.curve[-1] if np.isfinite(item.curve[-1]) else 0.0
        ratio = self.config_["events"]["exit_ratio"]
        self.reason.configure(
            text=f"Komşu saniyelerle ortalama: {level:.2f}. Aralık {self.enter:.2f} üstünde açılır, {self.enter * ratio:.2f} altına inince kapanır. "
            "Tek anlık sıçrama tek başına alarm üretmesin diye ortalama alınır."
        )
        self._draw_chart(item)

    def _draw_chart(self, item: Step) -> None:
        canvas, (width, height) = self.chart, CHART
        canvas.delete("all")
        x0, x1, y0, y1 = 48, width - 16, 34, height - 26
        span = max(self.end_s - self.start_s, 1.0)

        def x(second: float) -> float:
            return x0 + (min(max(second, self.start_s), self.end_s) - self.start_s) / span * (x1 - x0)

        def y(value: float) -> float:
            return y1 - value * (y1 - y0)

        legend = [("Skor", CALM), ("Modelin işaretlediği aralık", ALERT)] + ([("İnsan etiketi (gerçek kavga)", TRUTH)] if self.truth else [])
        at = x0
        for text, color in legend:
            canvas.create_rectangle(at, 12, at + 12, 20, fill=color, width=0)
            at = canvas.bbox(canvas.create_text(at + 18, 16, text=text, fill=MUTED, anchor="w", font=("Segoe UI", 9)))[2] + 22
        for event in item.events:
            canvas.create_rectangle(x(event["start_s"]), y0, x(event["end_s"]), y1, fill="#4a2329", width=0)
        for low, high in self.truth:
            canvas.create_rectangle(x(low), y1 - 5, x(high), y1, fill=TRUTH, width=0)
        for value in (0.0, 0.5, 1.0):
            canvas.create_line(x0, y(value), x1, y(value), fill=LINE)
            canvas.create_text(x0 - 8, y(value), text=f"{value:.1f}", fill=MUTED, anchor="e", font=("Segoe UI", 9))
        canvas.create_line(x0, y(self.enter), x1, y(self.enter), fill=TEXT, dash=(4, 3))
        canvas.create_text(x1, y(self.enter) - 8, text="alarm eşiği", fill=TEXT, anchor="e", font=("Segoe UI", 9))
        gap = next(size for size in (5, 10, 30, 60, 300, 600, 3600, 36000) if span / size <= 14)
        tick = np.ceil(self.start_s / gap) * gap
        while tick <= self.end_s:
            canvas.create_text(x(tick), y1 + 13, text=clock(tick)[3:8], fill=MUTED, font=("Segoe UI", 9))
            tick += gap
        points = [(x((i + 0.5) * self.step_s), y(v)) for i, v in enumerate(item.curve) if np.isfinite(v)]
        if len(points) > 1:
            canvas.create_line(*[value for point in points for value in point], fill=CALM, width=2)

    def _finish(self) -> None:
        events = self.current.events if self.current else []
        self.verdict.configure(text=f"Bitti: {len(events)} aralık bulundu", fg=TEXT)
        found = "\n".join(f"• {clock(e['start_s'])[3:8]} – {clock(e['end_s'])[3:8]}   (en yüksek skor {e['score']:.2f})" for e in events)
        self.reason.configure(text=found or "Bu bölümde eşiği geçen aralık yok.")

    def toggle(self) -> None:
        self.paused = not self.paused

    def close(self) -> None:
        self.halt.set()
        self.destroy()


def open_live(source: Path, config: dict, *, start_s: float = 0.0, end_s: float | None = None, truth=(), device: str = "auto") -> None:
    if config["scorer"].get("view", "roi") != "roi":
        raise JobError("Canlı pencere hareketli bölgeyi izleyen profiller içindir. Başka profil seçin.")
    LiveWindow(source, config, start_s=start_s, end_s=end_s, truth=list(truth), device=device).mainloop()
