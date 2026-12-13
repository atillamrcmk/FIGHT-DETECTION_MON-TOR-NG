"""Yerel aralık etiketleyici. Model tahmini göstermez."""

from __future__ import annotations

import argparse
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import cv2
from PIL import Image, ImageTk

from research.dataset_tools.annotations import AnnotationError, AnnotationRepository, next_revision


class Labeler(tk.Tk):
    def __init__(self, repository: AnnotationRepository) -> None:
        super().__init__()
        self.title("Zamansal etiketleme")
        self.geometry("980x720")
        self.repository = repository
        self.capture = None
        self.frame_index = 0
        self.frame_count = 0
        self.fps = 0.0
        self.photo = None
        self.playing = False
        self.sample_id = tk.StringVar(value="")
        self.start_ms = tk.StringVar(value="")
        self.end_ms = tk.StringVar(value="")
        self.label = tk.StringVar(value="VIOLENT_INTERVAL")
        self.annotation_id = tk.StringVar(value="")
        self.notes = tk.StringVar(value="")
        self._build()

    def _build(self) -> None:
        bar = ttk.Frame(self)
        bar.pack(fill="x", padx=8, pady=8)
        ttk.Button(bar, text="Video seç", command=self.open_video).pack(side="left")
        ttk.Button(bar, text="Oynat / Durdur", command=self.toggle).pack(side="left", padx=4)
        ttk.Button(bar, text="Önceki kare", command=lambda: self.step(-1)).pack(side="left")
        ttk.Button(bar, text="Sonraki kare", command=lambda: self.step(1)).pack(side="left", padx=4)
        ttk.Label(bar, textvariable=self.sample_id).pack(side="left", padx=8)
        self.image_label = ttk.Label(self)
        self.image_label.pack(fill="both", expand=True)
        form = ttk.Frame(self)
        form.pack(fill="x", padx=8, pady=8)
        ttk.Label(form, text="Etiket no").grid(row=0, column=0)
        ttk.Entry(form, textvariable=self.annotation_id, width=16).grid(row=0, column=1)
        ttk.Label(form, text="Etiket").grid(row=0, column=2)
        ttk.Combobox(
            form,
            textvariable=self.label,
            values=("NORMAL_INTERVAL", "VIOLENT_INTERVAL", "UNCERTAIN_INTERVAL", "UNOBSERVABLE_INTERVAL"),
            state="readonly",
            width=24,
        ).grid(row=0, column=3)
        ttk.Button(form, text="Başlangıç", command=self.mark_start).grid(row=1, column=0, pady=4)
        ttk.Entry(form, textvariable=self.start_ms, width=12).grid(row=1, column=1)
        ttk.Button(form, text="Bitiş", command=self.mark_end).grid(row=1, column=2)
        ttk.Entry(form, textvariable=self.end_ms, width=12).grid(row=1, column=3)
        ttk.Label(form, text="Not").grid(row=2, column=0)
        ttk.Entry(form, textvariable=self.notes, width=60).grid(row=2, column=1, columnspan=3, sticky="we")
        ttk.Button(form, text="Kaydet", command=self.save).grid(row=3, column=0, pady=6)
        ttk.Button(form, text="Seçiliyi yükle", command=self.load_selected).grid(row=3, column=1)
        self.listbox = tk.Listbox(self, height=6)
        self.listbox.pack(fill="x", padx=8, pady=4)
        self.status = ttk.Label(self, text="Model tahmini gösterilmez. Kayıtlar PENDING başlar. Sol/sağ kare, boşluk oynat, [ başlangıç, ] bitiş, Ctrl+S kaydet.")
        self.status.pack(fill="x", padx=8, pady=4)
        self.bind("<Left>", lambda event: self._shortcut(event, lambda: self.step(-1)))
        self.bind("<Right>", lambda event: self._shortcut(event, lambda: self.step(1)))
        self.bind("<space>", lambda event: self._shortcut(event, self.toggle))
        self.bind("<bracketleft>", lambda event: self._shortcut(event, self.mark_start))
        self.bind("<bracketright>", lambda event: self._shortcut(event, self.mark_end))
        self.bind("<Control-s>", lambda _event: self.save())

    def _shortcut(self, event, action) -> str | None:
        if isinstance(event.widget, (tk.Entry, ttk.Entry, ttk.Combobox)):
            return None
        action()
        return "break"

    def open_video(self) -> None:
        path = filedialog.askopenfilename(filetypes=(("Video", "*.mp4 *.avi *.mkv"),))
        if not path:
            return
        if self.capture is not None:
            self.capture.release()
        self.capture = cv2.VideoCapture(path)
        self.frame_count = int(self.capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        self.fps = float(self.capture.get(cv2.CAP_PROP_FPS) or 0.0)
        self.frame_index = 0
        self.sample_id.set(Path(path).stem)
        self.show()
        self.refresh_list()

    def current_ms(self) -> int | None:
        if self.fps <= 0:
            return None
        return int(round(self.frame_index * 1000.0 / self.fps))

    def show(self) -> None:
        if self.capture is None:
            return
        self.capture.set(cv2.CAP_PROP_POS_FRAMES, self.frame_index)
        ok, frame = self.capture.read()
        if not ok:
            self.status.configure(text="Kare okunamadı.")
            return
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb)
        image.thumbnail((960, 480))
        self.photo = ImageTk.PhotoImage(image)
        self.image_label.configure(image=self.photo)
        self.status.configure(text=f"Kare {self.frame_index} / {self.frame_count}  {self.current_ms()} ms")

    def step(self, delta: int) -> None:
        if self.capture is None:
            return
        self.frame_index = max(0, min(self.frame_count - 1, self.frame_index + delta))
        self.show()

    def toggle(self) -> None:
        self.playing = not self.playing
        if self.playing:
            self._play()

    def _play(self) -> None:
        if not self.playing or self.capture is None:
            return
        if self.frame_index >= self.frame_count - 1:
            self.playing = False
            return
        self.step(1)
        delay = int(1000 / self.fps) if self.fps > 0 else 40
        self.after(delay, self._play)

    def mark_start(self) -> None:
        value = self.current_ms()
        if value is not None:
            self.start_ms.set(str(value))

    def mark_end(self) -> None:
        value = self.current_ms()
        if value is not None:
            self.end_ms.set(str(value))

    def save(self) -> None:
        try:
            start = int(self.start_ms.get()) if self.start_ms.get().strip() else None
            end = int(self.end_ms.get()) if self.end_ms.get().strip() else None
            annotation_id = self.annotation_id.get().strip()
            existing = next((row for row in self.repository.list_rows() if row["annotation_id"] == annotation_id), None)
            self.repository.save(
                {
                    "sample_id": self.sample_id.get(),
                    "annotation_id": annotation_id,
                    "label": self.label.get(),
                    "start_ms": start,
                    "end_ms": end,
                    "review_status": "PENDING",
                    "annotation_source": "MANUAL",
                    "quality": "UNKNOWN",
                    "notes": self.notes.get(),
                    "revision": next_revision(existing),
                }
            )
        except (AnnotationError, ValueError) as exc:
            messagebox.showerror("Etiket", str(exc))
            return
        self.refresh_list()

    def refresh_list(self) -> None:
        self.listbox.delete(0, "end")
        sample = self.sample_id.get()
        for row in self.repository.list_rows():
            if sample and row["sample_id"] != sample:
                continue
            self.listbox.insert(
                "end",
                f"{row['annotation_id']} {row['label']} {row['start_ms']}-{row['end_ms']} {row['review_status']}",
            )

    def load_selected(self) -> None:
        selection = self.listbox.curselection()
        if not selection:
            return
        text = self.listbox.get(selection[0])
        annotation_id = text.split()[0]
        for row in self.repository.list_rows():
            if row["annotation_id"] == annotation_id:
                self.annotation_id.set(row["annotation_id"])
                self.label.set(row["label"])
                self.start_ms.set("" if row.get("start_ms") is None else str(row["start_ms"]))
                self.end_ms.set("" if row.get("end_ms") is None else str(row["end_ms"]))
                self.notes.set(row.get("notes") or "")
                break


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--store", type=Path, default=Path("research/datasets/annotations/intervals.jsonl"))
    args = parser.parse_args()
    app = Labeler(AnnotationRepository(args.store))
    app.mainloop()


if __name__ == "__main__":
    main()
