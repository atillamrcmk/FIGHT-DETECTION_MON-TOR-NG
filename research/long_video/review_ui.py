"""Önerilen aralıkları oynatıp onaylama veya reddetme penceresi. Yerel çalışır."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import cv2
from PIL import Image, ImageTk

from research.long_video.job import JobError, read_json
from research.long_video.review import decide, reviewed_events


COLUMNS = {
    "start": ("Başlangıç", 110),
    "end": ("Bitiş", 110),
    "duration_s": ("Süre (sn)", 80),
    "score": ("Skor", 70),
    "review_status": ("Karar", 100),
    "reviewer": ("İncelemeci", 140),
}


class ReviewWindow(tk.Tk):
    def __init__(self, job: Path) -> None:
        super().__init__()
        self.job = Path(job)
        self.title("Önerilen aralıkların incelenmesi")
        self.geometry("1040x760")
        self.capture = None
        self.photo = None
        self.timer = None
        self.reviewer = tk.StringVar()
        self.note = tk.StringVar()
        self._build()
        self.refresh()
        self.protocol("WM_DELETE_WINDOW", self.close)

    def _build(self) -> None:
        self.table = ttk.Treeview(self, columns=tuple(COLUMNS), show="headings", height=8)
        for key, (text, width) in COLUMNS.items():
            self.table.heading(key, text=text)
            self.table.column(key, width=width, anchor="w")
        self.table.pack(fill="x", padx=10, pady=(10, 4))
        self.table.bind("<<TreeviewSelect>>", lambda _event: self.play())
        notice = read_json(self.job / "events.json")["disclaimer"]
        ttk.Label(self, text=notice, wraplength=1000).pack(side="bottom", anchor="w", padx=10, pady=(0, 8))
        form = ttk.Frame(self)
        form.pack(side="bottom", fill="x", padx=10, pady=8)
        ttk.Label(form, text="İncelemeci").pack(side="left")
        ttk.Entry(form, textvariable=self.reviewer, width=18).pack(side="left", padx=4)
        ttk.Label(form, text="Not").pack(side="left")
        ttk.Entry(form, textvariable=self.note, width=40).pack(side="left", padx=4)
        ttk.Button(form, text="Yeniden oynat", command=self.play).pack(side="left", padx=(4, 16))
        for text, decision in (("Onayla", "ONAY"), ("Reddet", "RET"), ("Belirsiz", "BELIRSIZ")):
            ttk.Button(form, text=text, command=lambda value=decision: self.save(value)).pack(side="left", padx=2)
        self.screen = ttk.Label(self, anchor="center", text="Oynatmak için listeden bir aralık seçin.")
        self.screen.pack(fill="both", expand=True, padx=10)

    def refresh(self) -> None:
        self.rows = {row["event_id"]: row for row in reviewed_events(self.job)}
        for key, row in self.rows.items():
            values = [row[name] for name in COLUMNS]
            if self.table.exists(key):
                self.table.item(key, values=values)
            else:
                self.table.insert("", "end", iid=key, values=values)

    def play(self) -> None:
        self._stop()
        chosen = self.table.selection()
        if not chosen:
            return
        relative = self.rows[chosen[0]].get("clip_file")
        if not relative:
            self.screen.configure(image="", text="Bu iş klipsiz üretildi.")
            return
        self.capture = cv2.VideoCapture(str(self.job / relative))
        self._next()

    def _next(self) -> None:
        ok, frame = self.capture.read() if self.capture else (False, None)
        if not ok:
            self._stop()
            return
        scale = min(1000 / frame.shape[1], 440 / frame.shape[0])
        frame = cv2.resize(frame, None, fx=scale, fy=scale)
        self.photo = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)), master=self)
        self.screen.configure(image=self.photo, text="")
        fps = self.capture.get(cv2.CAP_PROP_FPS) or 25.0
        self.timer = self.after(max(1, int(1000 / fps)), self._next)

    def _stop(self) -> None:
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None
        if self.capture is not None:
            self.capture.release()
            self.capture = None

    def save(self, decision: str) -> None:
        chosen = self.table.selection()
        if not chosen:
            messagebox.showinfo("Seçim yok", "Önce listeden bir aralık seçin.", parent=self)
            return
        try:
            decide(self.job, chosen[0], decision, self.reviewer.get(), self.note.get())
        except JobError as exc:
            messagebox.showerror("Kaydedilmedi", str(exc), parent=self)
            return
        self.note.set("")
        self.refresh()

    def close(self) -> None:
        self._stop()
        self.destroy()


def open_window(job: Path) -> None:
    ReviewWindow(job).mainloop()
