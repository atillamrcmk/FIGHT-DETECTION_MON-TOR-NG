from __future__ import annotations

import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from app.incident_analysis.application.context import open_context
from app.incident_analysis.configuration.settings import IncidentSettings
from app.incident_analysis.domain.enums import BAND_TEXT_TR, REVIEW_TEXT_TR
from app.incident_analysis.domain.errors import IncidentError, SyncNotConfirmed
from app.incident_analysis.infrastructure.synchronization.math import (
    frame_from_nominal_fps,
    incident_time_to_source,
    source_time_to_incident,
)
from app.incident_analysis.presentation.playback import PlaybackHub
from app.incident_analysis.presentation.theme import ACCENT, BG, MUTED, PANEL, PANEL_2, TEXT, WARN, apply_theme

POSE_EDGES = (
    (5, 7), (7, 9), (6, 8), (8, 10), (5, 6), (5, 11), (6, 12),
    (11, 12), (11, 13), (13, 15), (12, 14), (14, 16),
)


class IncidentWorkspace:
    def __init__(self, master: tk.Misc | None = None, operator_name: str | None = None, settings: IncidentSettings | None = None) -> None:
        self.root = tk.Tk() if master is None else tk.Toplevel(master)
        apply_theme(self.root)
        self.root.title("Olay İnceleme")
        self.root.geometry("1440x860")
        self.root.minsize(1100, 700)
        self.settings = settings
        self.ctx = None
        self.player = PlaybackHub()
        self.incident_id: str | None = None
        self.selected_event_id: str | None = None
        self.layout_mode = tk.StringVar(value="1")
        self.rate_var = tk.StringVar(value="1")
        self.device_var = tk.StringVar(value="cpu")
        self.stride_var = tk.StringVar(value="1")
        self.filter_camera = tk.StringVar(value="Tümü")
        self.filter_type = tk.StringVar(value="Tümü")
        self.filter_status = tk.StringVar(value="Tümü")
        self.show_pose = tk.BooleanVar(value=True)
        self.show_box = tk.BooleanVar(value=True)
        self.show_label = tk.BooleanVar(value=True)
        self.show_time = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="Olay seçilmedi.")
        self.zoom = 1.0
        self.loop_range: tuple[int, int] | None = None
        self._photos: dict[str, tk.PhotoImage] = {}
        self._frames: dict[str, tuple[int, object]] = {}
        self._video_labels: dict[str, tk.Label] = {}
        self._view_start = 0
        self._px_per_ms = 0.05
        self._drag_origin: int | None = None
        self._last_job_message = ""
        if operator_name is None:
            operator_name = simpledialog.askstring("Operatör", "Operatör adı:", parent=self.root)
        if not operator_name or not str(operator_name).strip():
            self.root.destroy()
            return
        try:
            self.ctx = open_context(str(operator_name).strip(), settings)
        except IncidentError as exc:
            messagebox.showerror("Olay inceleme", str(exc), parent=self.root)
            self.root.destroy()
            return
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(40, self._poll)

    def close(self) -> None:
        self.player.close()
        if self.ctx is not None:
            self.ctx.close()
            self.ctx = None
        self.root.destroy()

    def _build(self) -> None:
        toolbar = ttk.Frame(self.root, padding=6)
        toolbar.pack(fill="x")
        for text, command in (
            ("Yeni olay", self._new_incident),
            ("Olay aç", self._open_incident),
            ("Video ekle", self._add_video),
            ("Senkronizasyon", self._sync_dialog),
            ("Analizi başlat", self._start_analysis),
            ("Analizi durdur", self._stop_analysis),
            ("Kaydet", self._save),
            ("Rapor oluştur", self._report),
        ):
            ttk.Button(toolbar, text=text, command=command).pack(side="left", padx=2)
        extra = ttk.Frame(self.root, padding=(6, 0))
        extra.pack(fill="x")
        for text, command in (
            ("Arşivle", self._archive),
            ("Dışa aktar", self._export),
            ("Sil", self._delete_incident),
            ("İzleri birleştir", self._merge_tracks),
            ("Birleştirmeyi geri al", self._undo_tracks),
        ):
            ttk.Button(extra, text=text, command=command).pack(side="left", padx=2)
        ttk.Label(extra, text="Cihaz").pack(side="left", padx=(12, 2))
        ttk.Combobox(extra, textvariable=self.device_var, values=("cpu", "cuda"), width=6, state="readonly").pack(side="left")
        ttk.Label(extra, text="Kare adımı").pack(side="left", padx=(8, 2))
        ttk.Entry(extra, textvariable=self.stride_var, width=4).pack(side="left")
        ttk.Label(extra, textvariable=self.status_var, style="Muted.TLabel").pack(side="right")

        paned = ttk.Panedwindow(self.root, orient="vertical")
        paned.pack(fill="both", expand=True, padx=6, pady=6)
        top = ttk.Panedwindow(paned, orient="horizontal")
        paned.add(top, weight=4)
        left = ttk.Frame(top, style="Panel.TFrame", padding=8)
        center = ttk.Frame(top, padding=4)
        right = ttk.Frame(top, style="Panel.TFrame", padding=8)
        top.add(left, weight=1)
        top.add(center, weight=3)
        top.add(right, weight=1)

        ttk.Label(left, text="Kameralar", style="Panel.TLabel").pack(anchor="w")
        self.source_list = tk.Listbox(left, bg=PANEL_2, fg=TEXT, selectbackground=ACCENT, activestyle="none", height=6, exportselection=False)
        self.source_list.pack(fill="x", pady=(2, 8))
        self.source_list.bind("<<ListboxSelect>>", lambda _e: self._open_visible_sources())
        ttk.Label(left, text="Geçici kişi izleri", style="Panel.TLabel").pack(anchor="w")
        self.track_list = tk.Listbox(left, bg=PANEL_2, fg=TEXT, selectbackground=ACCENT, activestyle="none", height=8, selectmode="extended", exportselection=False)
        self.track_list.pack(fill="x", pady=(2, 8))
        ttk.Label(left, text="Filtre", style="Panel.TLabel").pack(anchor="w")
        self.camera_filter = ttk.Combobox(left, textvariable=self.filter_camera, state="readonly")
        self.type_filter = ttk.Combobox(left, textvariable=self.filter_type, state="readonly")
        self.status_filter = ttk.Combobox(left, textvariable=self.filter_status, state="readonly")
        for box in (self.camera_filter, self.type_filter, self.status_filter):
            box.pack(fill="x", pady=2)
            box.bind("<<ComboboxSelected>>", lambda _e: self._fill_events())
        ttk.Label(left, text="Kronoloji", style="Panel.TLabel").pack(anchor="w", pady=(6, 0))
        self.event_list = tk.Listbox(left, bg=PANEL_2, fg=TEXT, selectbackground=ACCENT, activestyle="none", exportselection=False)
        self.event_list.pack(fill="both", expand=True, pady=2)
        self.event_list.bind("<<ListboxSelect>>", lambda _e: self._select_event())

        controls = ttk.Frame(center)
        controls.pack(fill="x")
        for text, command in (
            ("Oynat", self._play),
            ("Duraklat", self._pause),
            ("Kare geri", lambda: self._step(-1)),
            ("Kare ileri", lambda: self._step(1)),
            ("Birlikte", self._play_linked),
            ("Bu kamera", self._play_one),
            ("Yakınlaştır", lambda: self._set_zoom(self.zoom * 1.5)),
            ("Uzaklaştır", lambda: self._set_zoom(1.0)),
            ("Aralık tekrarı", self._arm_loop),
            ("Ekran görüntüsü", self._snapshot),
            ("Kesit dışa aktar", self._export_clip),
        ):
            ttk.Button(controls, text=text, command=command).pack(side="left", padx=1, pady=2)
        ttk.Combobox(controls, textvariable=self.rate_var, values=("0.25", "0.5", "1", "2"), width=4, state="readonly").pack(side="left", padx=4)
        ttk.Combobox(controls, textvariable=self.layout_mode, values=("1", "2", "4", "tam"), width=4, state="readonly").pack(side="left")
        self.layout_mode.trace_add("write", lambda *_: self._layout_videos())
        flags = ttk.Frame(center)
        flags.pack(fill="x")
        for text, var in (("Pose", self.show_pose), ("Kutu", self.show_box), ("Etiket", self.show_label), ("Zaman", self.show_time)):
            ttk.Checkbutton(flags, text=text, variable=var, command=self._redraw_cached).pack(side="left", padx=4)
        self.video_host = ttk.Frame(center)
        self.video_host.pack(fill="both", expand=True)

        ttk.Label(right, text="Seçili kayıt", style="Panel.TLabel").pack(anchor="w")
        self.detail = tk.Text(right, height=18, bg=PANEL_2, fg=TEXT, insertbackground=TEXT, wrap="word", relief="flat")
        self.detail.pack(fill="both", expand=True, pady=4)
        ttk.Label(right, text="Operatör notu", style="PanelMuted.TLabel").pack(anchor="w")
        self.note_box = tk.Text(right, height=4, bg=PANEL_2, fg=TEXT, insertbackground=TEXT, wrap="word", relief="flat")
        self.note_box.pack(fill="x")
        ttk.Label(right, text="Doğrulama sonrası ifade", style="PanelMuted.TLabel").pack(anchor="w", pady=(4, 0))
        self.action_var = tk.StringVar()
        ttk.Entry(right, textvariable=self.action_var).pack(fill="x", pady=2)
        row = ttk.Frame(right, style="Panel.TFrame")
        row.pack(fill="x", pady=4)
        ttk.Button(row, text="Doğrula", command=lambda: self._decide("CONFIRMED")).pack(side="left", padx=2)
        ttk.Button(row, text="Reddet", command=lambda: self._decide("REJECTED")).pack(side="left", padx=2)
        ttk.Button(row, text="Belirsiz", command=lambda: self._decide("UNCERTAIN")).pack(side="left", padx=2)
        ttk.Label(
            right,
            text="ByteTrack ve BoT-SORT bağlı değil. Ses senkronu yok. Otomatik sonuç karar değildir.",
            style="PanelMuted.TLabel",
            wraplength=280,
        ).pack(anchor="w", pady=(8, 0))

        self.timeline = tk.Canvas(paned, height=180, bg=PANEL, highlightthickness=0)
        paned.add(self.timeline, weight=1)
        self.timeline.bind("<Button-1>", self._timeline_down)
        self.timeline.bind("<B1-Motion>", self._timeline_drag)
        self.timeline.bind("<ButtonRelease-1>", self._timeline_up)
        self.timeline.bind("<MouseWheel>", self._timeline_zoom)

    def import_clip_path(self, path: str) -> None:
        self._guard()
        if not self.incident_id:
            incident = self.ctx.incidents.create(
                title="Alarm klibi",
                event_date=_today(),
                description="Canlı analiz klibinden aktarıldı.",
            )
            self.incident_id = incident.incident_id
        self.ctx.videos.add_path(self.incident_id, Path(path))
        self.refresh()

    def refresh(self) -> None:
        if self.ctx is None or not self.incident_id:
            return
        incident = self.ctx.repo.get_incident(self.incident_id)
        sources = self.ctx.repo.list_sources(self.incident_id)
        self.source_list.delete(0, "end")
        for source in sources:
            mark = source.health if source.health != "OK" else source.sync_state
            self.source_list.insert("end", f"{source.camera_id}  {source.file_name}  [{mark}]")
        self.track_list.delete(0, "end")
        self._track_rows = []
        for track in self.ctx.repo.list_tracks(self.incident_id):
            source = self.ctx.repo.get_source(track.source_id)
            camera = source.camera_id if source else track.source_id
            flag = " belirsiz" if track.ambiguity else ""
            self.track_list.insert("end", f"{track.person_label}  {camera}  TRACK-{track.local_track_id}{flag}")
            self._track_rows.append(track.row_id)
        cameras = ["Tümü"] + [source.camera_id for source in sources]
        types = ["Tümü"] + sorted({event.event_type for event in self.ctx.repo.list_events(self.incident_id)})
        statuses = ["Tümü", "PENDING", "CONFIRMED", "REJECTED", "UNCERTAIN", "INSUFFICIENT"]
        self.camera_filter["values"] = cameras
        self.type_filter["values"] = types
        self.status_filter["values"] = statuses
        self._fill_events()
        self._draw_timeline()
        if incident:
            self.status_var.set(f"{incident.number}  {incident.title}  {incident.status}")
        self._open_visible_sources()

    def _fill_events(self) -> None:
        if self.ctx is None or not self.incident_id:
            return
        camera = None if self.filter_camera.get() in {"", "Tümü"} else self.filter_camera.get()
        event_type = None if self.filter_type.get() in {"", "Tümü"} else self.filter_type.get()
        status = None if self.filter_status.get() in {"", "Tümü"} else self.filter_status.get()
        built = self.ctx.timeline.build(self.incident_id, camera_id=camera, event_type=event_type, review_status=status)
        self._rows = list(built["synced"]) + list(built["unsynced"])
        self.event_list.delete(0, "end")
        if built["warning"]:
            self.event_list.insert("end", built["warning"])
            self._rows.insert(0, None)
        for row in self._rows:
            if row is None:
                continue
            clock = "ortak" if row.synced else "kaynak saati"
            review = REVIEW_TEXT_TR.get(row.review_status, row.review_status)
            mark = " *" if row.needs_review else ""
            self.event_list.insert("end", f"{row.time_label}  {row.event_type}  {review}{mark}  [{clock}]")
        self._draw_timeline()

    def _guard(self) -> None:
        if self.ctx is None:
            raise IncidentError("Çalışma alanı kapalı.")

    def _require_incident(self) -> str:
        self._guard()
        if not self.incident_id:
            raise IncidentError("Önce bir olay açın.")
        return self.incident_id

    def _new_incident(self) -> None:
        try:
            self._guard()
            title = simpledialog.askstring("Yeni olay", "Başlık:", parent=self.root)
            if not title:
                return
            number = simpledialog.askstring("Yeni olay", "Olay numarası (boş bırakılırsa otomatik):", parent=self.root) or ""
            event_date = simpledialog.askstring("Yeni olay", "Tarih (YYYY-AA-GG):", initialvalue=_today(), parent=self.root)
            if not event_date:
                return
            description = simpledialog.askstring("Yeni olay", "Açıklama:", parent=self.root) or ""
            incident = self.ctx.incidents.create(title=title, event_date=event_date, description=description, number=number)
            self.incident_id = incident.incident_id
            self.refresh()
        except IncidentError as exc:
            messagebox.showerror("Olay", str(exc), parent=self.root)

    def _open_incident(self) -> None:
        try:
            self._guard()
            incidents = self.ctx.repo.list_incidents()
            if not incidents:
                messagebox.showinfo("Olay", "Kayıtlı olay yok.", parent=self.root)
                return
            choice = self._pick("Olay aç", [f"{item.number}  {item.title}  {item.status}" for item in incidents])
            if choice is None:
                return
            self.incident_id = incidents[choice].incident_id
            self.refresh()
        except IncidentError as exc:
            messagebox.showerror("Olay", str(exc), parent=self.root)

    def _add_video(self) -> None:
        try:
            incident_id = self._require_incident()
            paths = filedialog.askopenfilenames(
                parent=self.root,
                title="Video ekle",
                filetypes=[("Video", "*.mp4 *.avi *.mkv *.mov"), ("Tümü", "*.*")],
            )
            for path in paths:
                source = self.ctx.videos.add_path(incident_id, Path(path))
                if source.health != "OK":
                    messagebox.showwarning("Video", f"{source.file_name}: {source.health_detail or source.health}", parent=self.root)
            self.refresh()
        except IncidentError as exc:
            messagebox.showerror("Video", str(exc), parent=self.root)

    def _save(self) -> None:
        try:
            incident_id = self._require_incident()
            notes = self.note_box.get("1.0", "end").strip()
            self.ctx.incidents.save_notes(incident_id, notes)
            self.status_var.set("Kaydedildi.")
        except IncidentError as exc:
            messagebox.showerror("Kayıt", str(exc), parent=self.root)

    def _archive(self) -> None:
        try:
            self.ctx.incidents.archive(self._require_incident())
            self.refresh()
        except IncidentError as exc:
            messagebox.showerror("Arşiv", str(exc), parent=self.root)

    def _export(self) -> None:
        try:
            incident_id = self._require_incident()
            path = filedialog.asksaveasfilename(parent=self.root, defaultextension=".json", filetypes=[("JSON", "*.json")])
            if path:
                self.ctx.incidents.export_metadata(incident_id, Path(path))
        except IncidentError as exc:
            messagebox.showerror("Dışa aktarma", str(exc), parent=self.root)

    def _delete_incident(self) -> None:
        try:
            incident_id = self._require_incident()
            if not messagebox.askyesno("Sil", "Türetilmiş inceleme dosyaları silinecek. Orijinal videolar durur.", parent=self.root):
                return
            self.ctx.incidents.delete(incident_id)
            self.incident_id = None
            self.source_list.delete(0, "end")
            self.event_list.delete(0, "end")
            self.status_var.set("Olay silindi.")
        except IncidentError as exc:
            messagebox.showerror("Silme", str(exc), parent=self.root)

    def _report(self) -> None:
        try:
            incident_id = self._require_incident()
            folder = filedialog.askdirectory(parent=self.root, title="Rapor klasörü")
            if not folder:
                return
            base = Path(folder) / incident_id
            self.ctx.reports.write_json(incident_id, base.with_suffix(".json"))
            self.ctx.reports.write_csv(incident_id, Path(str(base) + ".csv"))
            try:
                self.ctx.reports.write_pdf(incident_id, base.with_suffix(".pdf"))
            except IncidentError as exc:
                messagebox.showwarning("PDF", str(exc), parent=self.root)
            self.status_var.set("Rapor yazıldı.")
        except IncidentError as exc:
            messagebox.showerror("Rapor", str(exc), parent=self.root)

    def _start_analysis(self) -> None:
        try:
            incident_id = self._require_incident()
            from app.incident_analysis.infrastructure.pose_provider import resolve_device

            resolve_device(self.device_var.get())
            stride = int(self.stride_var.get())
            if stride < 1:
                raise IncidentError("Kare adımı 1 veya daha büyük olmalıdır.")
            warnings = self.ctx.videos.recheck_integrity(incident_id)
            if warnings and not messagebox.askyesno("Bütünlük", "\n".join(warnings) + "\n\nDeğişen dosyayı yeni referans olarak işaretleyip devam edilsin mi?", parent=self.root):
                return
            if warnings:
                for source in self.ctx.repo.list_sources(incident_id):
                    if source.stale_reason:
                        self.ctx.videos.acknowledge_change(source.source_id)
            self.ctx.jobs.start(incident_id, device=self.device_var.get(), stride=stride)
            self.status_var.set("Analiz çalışıyor.")
        except IncidentError as exc:
            messagebox.showerror("Analiz", str(exc), parent=self.root)
        except ValueError:
            messagebox.showerror("Analiz", "Kare adımı sayı olmalıdır.", parent=self.root)

    def _stop_analysis(self) -> None:
        if self.ctx:
            self.ctx.jobs.request_cancel()

    def _sync_dialog(self) -> None:
        try:
            incident_id = self._require_incident()
            sources = self.ctx.repo.list_sources(incident_id)
            if len(sources) < 1:
                raise IncidentError("Video kaynağı yok.")
            dialog = tk.Toplevel(self.root)
            dialog.title("Senkronizasyon")
            dialog.configure(bg=BG)
            apply_theme(dialog)
            ttk.Label(dialog, text="Ses tabanlı senkron bu sürümde yok. Öneri onaylanmadan ortak saat kullanılmaz.").pack(anchor="w", padx=8, pady=6)
            labels = [f"{source.camera_id} {source.source_id}" for source in sources]
            source_box = ttk.Combobox(dialog, values=labels, state="readonly")
            ref_box = ttk.Combobox(dialog, values=labels, state="readonly")
            source_box.pack(fill="x", padx=8, pady=2)
            ref_box.pack(fill="x", padx=8, pady=2)
            ttk.Label(dialog, text="Kamera kaydırması (ms)").pack(anchor="w", padx=8)
            offset_var = tk.StringVar(value="0")
            ttk.Entry(dialog, textvariable=offset_var).pack(fill="x", padx=8, pady=2)
            ttk.Label(dialog, text="Başlangıç zamanı (ISO)").pack(anchor="w", padx=8)
            start_var = tk.StringVar()
            ttk.Entry(dialog, textvariable=start_var).pack(fill="x", padx=8, pady=2)
            visual_status = tk.StringVar(value="")
            ttk.Label(dialog, textvariable=visual_status, wraplength=420).pack(anchor="w", padx=8, pady=2)
            if labels:
                source_box.current(min(1, len(labels) - 1))
                ref_box.current(0)

            def selected(box):
                index = box.current()
                if index < 0:
                    raise IncidentError("Kamera seçin.")
                return sources[index]

            def propose_meta():
                item = self.ctx.sync.propose_from_metadata(incident_id, selected(source_box).source_id, selected(ref_box).source_id)
                messagebox.showinfo("Senkron", f"{item.state}: {item.note}\nOfset {item.offset_ms} ms", parent=dialog)

            def propose_marks():
                target = selected(source_box)
                reference = selected(ref_box)
                target_time = self._shown_time(target.source_id)
                ref_time = self._shown_time(reference.source_id)
                if target_time is None or ref_time is None:
                    raise IncidentError("İşaret için iki kameranın karesi açık olmalıdır.")
                item = self.ctx.sync.propose_from_marks(incident_id, target.source_id, target_time, reference.source_id, ref_time)
                messagebox.showinfo("Senkron", f"{item.state}: {item.note}\nOfset {item.offset_ms} ms", parent=dialog)

            def propose_shift():
                try:
                    milliseconds = int(offset_var.get().strip())
                except ValueError as exc:
                    raise IncidentError("Kaydırma milisaniye olarak yazılmalıdır.") from exc
                item = self.ctx.sync.propose_manual_shift(
                    incident_id,
                    selected(source_box).source_id,
                    selected(ref_box).source_id,
                    milliseconds,
                )
                messagebox.showinfo("Senkron", f"{item.state}: {item.note}\nOfset {item.offset_ms} ms", parent=dialog)

            def save_start():
                text = start_var.get().strip()
                if not text:
                    raise IncidentError("Başlangıç zamanı boş.")
                self.ctx.sync.set_start_time(selected(source_box).source_id, text)
                messagebox.showinfo("Senkron", "Başlangıç zamanı kaydedildi. Metadata önerisi bundan sonra hesaplanır.", parent=dialog)

            def propose_visual():
                target = selected(source_box)
                reference = selected(ref_box)
                visual_status.set("İlk karelerin parlaklığı okunuyor.")

                def work() -> None:
                    try:
                        from app.incident_analysis.infrastructure.video.cursor import brightness_prefix

                        ref_signal, ref_step = brightness_prefix(Path(reference.file_path), reference.fps or 25.0)
                        src_signal, src_step = brightness_prefix(Path(target.file_path), target.fps or 25.0)
                        sample = ref_step if ref_step > 0 else src_step
                        if sample <= 0 or len(ref_signal) < 8 or len(src_signal) < 8:
                            raise IncidentError("Görüntü sinyali için yeterli kare okunamadı. Ofset üretilmedi.")

                        def finish() -> None:
                            if not dialog.winfo_exists():
                                return
                            try:
                                item = self.ctx.sync.propose_from_visual(
                                    incident_id,
                                    target.source_id,
                                    reference.source_id,
                                    ref_signal,
                                    src_signal,
                                    sample,
                                )
                            except IncidentError as err:
                                visual_status.set(str(err))
                                messagebox.showerror("Senkron", str(err), parent=dialog)
                                return
                            visual_status.set(f"{item.state}: {item.note}")

                        self.root.after(0, finish)
                    except Exception as exc:
                        def fail(err: BaseException = exc) -> None:
                            if dialog.winfo_exists():
                                visual_status.set(str(err))
                                messagebox.showerror("Senkron", str(err), parent=dialog)

                        self.root.after(0, fail)

                threading.Thread(target=work, name="visual-sync", daemon=True).start()

            def confirm_latest():
                rows = [row for row in self.ctx.repo.list_offsets(incident_id) if row.source_id == selected(source_box).source_id]
                if not rows:
                    raise IncidentError("Onaylanacak öneri yok.")
                self.ctx.sync.confirm(rows[-1].offset_id)
                self.refresh()
                messagebox.showinfo("Senkron", "Ofset onaylandı.", parent=dialog)

            for text, fn in (
                ("Metadatadan öner", propose_meta),
                ("İşaret noktasından öner", propose_marks),
                ("Kaydırmayı öner", propose_shift),
                ("Başlangıcı kaydet", save_start),
                ("Görüntüden öner", propose_visual),
                ("Son öneriyi onayla", confirm_latest),
            ):
                ttk.Button(dialog, text=text, command=lambda fn=fn: self._run(fn)).pack(fill="x", padx=8, pady=2)
        except IncidentError as exc:
            messagebox.showerror("Senkron", str(exc), parent=self.root)

    def _merge_tracks(self) -> None:
        try:
            incident_id = self._require_incident()
            indexes = list(self.track_list.curselection())
            row_ids = [self._track_rows[index] for index in indexes]
            self.ctx.tracks.merge(incident_id, row_ids)
            self.refresh()
        except IncidentError as exc:
            messagebox.showerror("İzler", str(exc), parent=self.root)

    def _undo_tracks(self) -> None:
        try:
            self.ctx.tracks.undo(self._require_incident())
            self.refresh()
        except IncidentError as exc:
            messagebox.showerror("İzler", str(exc), parent=self.root)

    def _visible_sources(self):
        sources = self.ctx.repo.list_sources(self.incident_id) if self.ctx and self.incident_id else []
        picked = list(self.source_list.curselection())
        if picked:
            sources = [sources[index] for index in picked if index < len(sources)]
        mode = self.layout_mode.get()
        if mode == "tam":
            return sources[:1]
        return sources[: {"1": 1, "2": 2, "4": 4}.get(mode, 1)]

    def _open_visible_sources(self) -> None:
        if not self.ctx or not self.incident_id:
            return
        for source in self._visible_sources():
            if source.health in {"CORRUPT", "UNSUPPORTED", "MISSING"}:
                continue
            self.player.submit({"cmd": "open", "source_id": source.source_id, "path": source.file_path, "fps": source.fps or 25})
        self._layout_videos()

    def _layout_videos(self) -> None:
        for child in self.video_host.winfo_children():
            child.destroy()
        self._video_labels = {}
        sources = self._visible_sources() if self.incident_id else []
        columns = 1 if len(sources) <= 1 else 2
        for index, source in enumerate(sources):
            label = tk.Label(self.video_host, bg="#000000")
            label.grid(row=index // columns, column=index % columns, sticky="nsew", padx=2, pady=2)
            self.video_host.columnconfigure(index % columns, weight=1)
            self.video_host.rowconfigure(index // columns, weight=1)
            self._video_labels[source.source_id] = label
        self._redraw_cached()

    def _play(self) -> None:
        self._play_sources(self._visible_sources(), linked=False)

    def _play_one(self) -> None:
        sources = self._visible_sources()
        if sources:
            self._play_sources(sources[:1], linked=False)

    def _play_linked(self) -> None:
        try:
            sources = self._visible_sources()
            for source in sources:
                self.ctx.sync.require_offset(source)
            self._play_sources(sources, linked=True)
        except SyncNotConfirmed as exc:
            messagebox.showwarning("Oynatma", str(exc), parent=self.root)

    def _play_sources(self, sources, linked: bool) -> None:
        rate = float(self.rate_var.get() or 1)
        for source in sources:
            self.player.submit({"cmd": "play", "source_id": source.source_id, "rate": rate})
        self.status_var.set("Birlikte oynatılıyor." if linked else "Oynatılıyor.")

    def _pause(self) -> None:
        for source in self._visible_sources():
            self.player.submit({"cmd": "pause", "source_id": source.source_id})

    def _step(self, delta: int) -> None:
        sources = self._visible_sources()
        if not sources:
            return
        primary = sources[0]
        shown = self._frames.get(primary.source_id)
        current = 0 if shown is None else int(shown[0])
        target = max(0, current + delta)
        if len(sources) > 1:
            try:
                for source in sources:
                    self.ctx.sync.require_offset(source)
                self._seek_incident(self._incident_time_for_frame(primary, target))
                return
            except SyncNotConfirmed:
                pass
        self.player.submit({"cmd": "seek", "source_id": primary.source_id, "frame": target})

    def _set_zoom(self, value: float) -> None:
        self.zoom = min(4.0, max(1.0, value))
        self._redraw_cached()

    def _arm_loop(self) -> None:
        if not self.loop_range:
            self.status_var.set("Zaman çizelgesinden bir aralık sürükleyin.")
            return
        for source in self._visible_sources():
            start = self._frame_for_source_time(source, self.loop_range[0])
            end = self._frame_for_source_time(source, self.loop_range[1])
            self.player.submit({"cmd": "loop", "source_id": source.source_id, "range": (start, max(start, end))})
        self._play()

    def _snapshot(self) -> None:
        try:
            incident_id = self._require_incident()
            for source_id, (frame_index, frame) in self._frames.items():
                source_time = self._time_of(source_id, frame_index)
                self.ctx.evidence.save_image(
                    incident_id,
                    source_id,
                    frame,
                    kind="raw_frame",
                    frame_index=frame_index,
                    source_time_ms=source_time,
                    timeline_ms=self._incident_time(source_id, source_time),
                    event_id=self.selected_event_id,
                    note="Ham kare. İşaretleme içermez.",
                )
                if self.show_box.get() or self.show_pose.get() or self.show_label.get():
                    drawn = self._annotate(frame, source_id, frame_index, source_time)
                    self.ctx.evidence.save_image(
                        incident_id,
                        source_id,
                        drawn,
                        kind="annotated_frame",
                        frame_index=frame_index,
                        source_time_ms=source_time,
                        timeline_ms=self._incident_time(source_id, source_time),
                        event_id=self.selected_event_id,
                        note="Algoritma işaretlemesi. Orijinal kare değildir.",
                    )
            self.status_var.set("Ekran görüntüsü kaydedildi.")
        except IncidentError as exc:
            messagebox.showerror("Görüntü", str(exc), parent=self.root)

    def _export_clip(self) -> None:
        try:
            incident_id = self._require_incident()
            if not self.loop_range:
                raise IncidentError("Önce zaman çizelgesinden bir aralık seçin.")
            for source in self._visible_sources():
                start = self._frame_for_source_time(source, self.loop_range[0])
                end = self._frame_for_source_time(source, self.loop_range[1])
                self.ctx.evidence.export_clip(incident_id, source.source_id, start, max(start, end))
            self.status_var.set("Kesit dışa aktarıldı.")
        except IncidentError as exc:
            messagebox.showerror("Kesit", str(exc), parent=self.root)

    def _decide(self, status: str) -> None:
        try:
            if not self.selected_event_id:
                raise IncidentError("Kayıt seçilmedi.")
            action = self.action_var.get().strip() or None
            if action and status != "CONFIRMED":
                raise IncidentError("İfade yalnızca doğrulama ile kaydedilir.")
            note = self.note_box.get("1.0", "end").strip()
            self.ctx.events.decide(self.selected_event_id, status, note=note, action_label=action)
            self.refresh()
        except IncidentError as exc:
            messagebox.showerror("İnceleme", str(exc), parent=self.root)

    def _select_event(self) -> None:
        if not self.ctx or not hasattr(self, "_rows"):
            return
        picked = self.event_list.curselection()
        if not picked:
            return
        row = self._rows[picked[0]]
        if row is None:
            return
        self.selected_event_id = row.event_id
        event = self.ctx.repo.get_event(row.event_id)
        self.detail.delete("1.0", "end")
        if event is None:
            return
        lines = [
            event.description,
            "",
            f"Tür: {event.event_type}",
            f"Durum: {REVIEW_TEXT_TR.get(event.review_status, event.review_status)}",
            f"Kaynak zamanı: {event.start_ms}–{event.end_ms} ms",
            f"İzler: {', '.join(event.related_track_ids) or '-'}",
            f"Kameralar: {', '.join(event.source_ids)}",
            "Sınırlar:",
            *([f"- {item}" for item in event.limitations] or ["- Yok"]),
        ]
        if event.relations:
            lines.append("İlişkiler:")
            for relation in event.relations:
                lines.append(f"- {relation.get('relation')} / {relation.get('event_id')}")
        quality = self._quality_for(event)
        if quality:
            lines.append("Kalite:")
            for key, value in quality.items():
                lines.append(f"- {key}: {BAND_TEXT_TR.get(str(value), str(value))}")
        self.detail.insert("1.0", "\n".join(lines))
        if row.synced and row.incident_ms is not None:
            self._seek_incident(row.incident_ms)
        elif event.source_ids:
            source = self.ctx.repo.get_source(event.source_ids[0])
            if source:
                frame = self.ctx.repo.nearest_frame(source.source_id, event.start_ms)
                target = frame[0] if frame else self._frame_for_source_time(source, event.start_ms)
                self.player.submit({"cmd": "seek", "source_id": source.source_id, "frame": target})

    def _quality_for(self, event) -> dict:
        for observation in self.ctx.repo.list_observations(event.incident_id):
            if observation.observation_type == event.event_type and observation.start_ms == event.start_ms:
                return observation.quality
        return {}

    def _seek_incident(self, incident_ms: int) -> None:
        for source in self._visible_sources():
            offset = self.ctx.sync.effective_offset_ms(source)
            if offset is None:
                continue
            source_ms = incident_time_to_source(incident_ms, offset)
            self.player.submit({"cmd": "seek", "source_id": source.source_id, "frame": self._frame_for_source_time(source, source_ms)})

    def _frame_for_source_time(self, source, time_ms: int) -> int:
        found = self.ctx.repo.nearest_frame(source.source_id, max(0, int(time_ms)))
        if found:
            return found[0]
        if source.fps > 0 and source.frame_count > 0:
            return frame_from_nominal_fps(max(0, int(time_ms)), source.fps, source.frame_count)
        return 0

    def _incident_time_for_frame(self, source, frame_index: int) -> int:
        source_ms = self._time_of(source.source_id, frame_index) or 0
        offset = self.ctx.sync.effective_offset_ms(source) or 0
        return source_time_to_incident(source_ms, offset)

    def _time_of(self, source_id: str, frame_index: int) -> int | None:
        exact = self.ctx.repo.time_for_frame(source_id, frame_index)
        if exact is not None:
            return exact
        source = self.ctx.repo.get_source(source_id)
        if source and source.fps > 0:
            return int(round(frame_index * 1000.0 / source.fps))
        return None

    def _shown_time(self, source_id: str) -> int | None:
        shown = self._frames.get(source_id)
        if shown is None:
            return None
        return self._time_of(source_id, shown[0])

    def _incident_time(self, source_id: str, source_ms: int | None) -> int | None:
        if source_ms is None:
            return None
        source = self.ctx.repo.get_source(source_id)
        if source is None:
            return None
        offset = self.ctx.sync.effective_offset_ms(source)
        if offset is None:
            return None
        return source_time_to_incident(source_ms, offset)

    def _poll(self) -> None:
        if self.ctx is None:
            return
        for message in self.player.poll():
            if message.get("type") == "frame":
                self._frames[message["source_id"]] = (message["frame_index"], message["frame"])
                self._paint(message["source_id"])
            elif message.get("type") == "error":
                self.status_var.set(message.get("message") or "Oynatma hatası")
        job = self.ctx.jobs.state
        if job.get("status") == "running":
            eta = job.get("eta_s")
            eta_text = f" kalan ~{eta} sn" if eta is not None else ""
            self.status_var.set(f"Analiz {job.get('frames_done')}/{job.get('frames_total')}{eta_text}")
            note = str(job.get("message") or "")
            if note.endswith("tamamlandı.") and note != self._last_job_message:
                self._last_job_message = note
                self.refresh()
        elif job.get("status") not in {None, "idle"} and job.get("message"):
            if job.get("error"):
                self.status_var.set(str(job.get("status")) + " — " + str(job.get("error")).splitlines()[0])
            self.refresh()
            self.ctx.jobs.state["message"] = ""
        self.root.after(40, self._poll)

    def _paint(self, source_id: str) -> None:
        label = self._video_labels.get(source_id)
        shown = self._frames.get(source_id)
        if label is None or shown is None:
            return
        frame_index, frame = shown
        image = frame
        if self.show_pose.get() or self.show_box.get() or self.show_label.get() or self.show_time.get():
            image = self._annotate(frame, source_id, frame_index, self._time_of(source_id, frame_index))
        else:
            image = frame
        self._photos[source_id] = _photo(image, max(160, label.winfo_width()), max(120, label.winfo_height()), self.zoom)
        label.configure(image=self._photos[source_id])

    def _redraw_cached(self) -> None:
        for source_id in list(self._frames):
            self._paint(source_id)

    def _annotate(self, frame, source_id: str, frame_index: int, source_time: int | None):
        import cv2

        image = frame.copy()
        if self.show_box.get() or self.show_pose.get() or self.show_label.get():
            for track in self.ctx.repo.frame_tracks_at(source_id, frame_index):
                x1, y1, x2, y2 = int(track["x1"]), int(track["y1"]), int(track["x2"]), int(track["y2"])
                if self.show_box.get():
                    cv2.rectangle(image, (x1, y1), (x2, y2), (96, 165, 250), 1)
                if self.show_label.get():
                    cv2.putText(image, track["person_label"], (x1, max(12, y1 - 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (229, 231, 235), 1, cv2.LINE_AA)
                points = track.get("keypoints") or []
                if self.show_pose.get() and points:
                    for a, b in POSE_EDGES:
                        if a >= len(points) or b >= len(points):
                            continue
                        if points[a][2] < 0.25 or points[b][2] < 0.25:
                            continue
                        cv2.line(image, (int(points[a][0]), int(points[a][1])), (int(points[b][0]), int(points[b][1])), (148, 163, 184), 1)
        if self.show_time.get():
            text = "zaman yok" if source_time is None else f"{source_time} ms"
            cv2.putText(image, text, (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (229, 231, 235), 1, cv2.LINE_AA)
        return image

    def _draw_timeline(self) -> None:
        self.timeline.delete("all")
        if not self.ctx or not self.incident_id:
            return
        sources = self.ctx.repo.list_sources(self.incident_id)
        width = max(self.timeline.winfo_width(), 400)
        duration = max([source.duration_ms for source in sources] + [1000])
        left = 90
        usable = max(100, width - left - 10)
        self._px_per_ms = max(self._px_per_ms, usable / duration)
        events = [] if not hasattr(self, "_rows") else [row for row in self._rows if row is not None]
        y = 8
        for source in sources:
            self.timeline.create_text(8, y + 8, anchor="w", fill=MUTED, text=source.camera_id)
            span = max(1, source.duration_ms) * self._px_per_ms
            self.timeline.create_rectangle(left, y, left + span, y + 16, fill=PANEL_2, outline="")
            y += 22
        y += 6
        self.timeline.create_text(8, y + 8, anchor="w", fill=MUTED, text="Olay")
        for row in events:
            stamp = row.incident_ms if row.incident_ms is not None else row.source_ms
            x = left + (stamp - self._view_start) * self._px_per_ms
            color = WARN if row.needs_review else ACCENT
            self.timeline.create_rectangle(x, y, x + 8, y + 18, fill=color, outline="")
        if self.loop_range:
            a = left + (self.loop_range[0] - self._view_start) * self._px_per_ms
            b = left + (self.loop_range[1] - self._view_start) * self._px_per_ms
            self.timeline.create_rectangle(a, 0, b, 170, outline=ACCENT, width=1)

    def _timeline_ms(self, x: int) -> int:
        return int(self._view_start + (x - 90) / max(self._px_per_ms, 0.0001))

    def _timeline_down(self, event) -> None:
        self._drag_origin = self._timeline_ms(event.x)

    def _timeline_drag(self, event) -> None:
        if self._drag_origin is None:
            return
        current = self._timeline_ms(event.x)
        self.loop_range = (min(self._drag_origin, current), max(self._drag_origin, current))
        self._draw_timeline()

    def _timeline_up(self, event) -> None:
        if self._drag_origin is None:
            return
        current = self._timeline_ms(event.x)
        if abs(current - self._drag_origin) < 80:
            self._seek_from_timeline(current)
            self.loop_range = None
        else:
            self.loop_range = (min(self._drag_origin, current), max(self._drag_origin, current))
        self._drag_origin = None
        self._draw_timeline()

    def _timeline_zoom(self, event) -> None:
        factor = 1.2 if event.delta > 0 else 0.8
        self._px_per_ms = min(2.0, max(0.002, self._px_per_ms * factor))
        self._draw_timeline()

    def _seek_from_timeline(self, stamp: int) -> None:
        sources = self._visible_sources()
        if sources and all(self.ctx.sync.effective_offset_ms(source) is not None for source in sources):
            self._seek_incident(stamp)
            return
        if sources:
            source = sources[0]
            self.player.submit({"cmd": "seek", "source_id": source.source_id, "frame": self._frame_for_source_time(source, stamp)})

    def _pick(self, title: str, values: list[str]) -> int | None:
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.configure(bg=BG)
        box = tk.Listbox(dialog, bg=PANEL_2, fg=TEXT, width=80, height=min(12, len(values)))
        for value in values:
            box.insert("end", value)
        box.pack(fill="both", expand=True)
        chosen: dict[str, int | None] = {"index": None}

        def ok() -> None:
            picked = box.curselection()
            chosen["index"] = picked[0] if picked else None
            dialog.destroy()

        ttk.Button(dialog, text="Aç", command=ok).pack()
        dialog.grab_set()
        self.root.wait_window(dialog)
        return chosen["index"]

    def _run(self, fn) -> None:
        try:
            fn()
        except IncidentError as exc:
            messagebox.showerror("İşlem", str(exc), parent=self.root)


def _photo(frame, width: int, height: int, zoom: float) -> tk.PhotoImage:
    import cv2

    image = frame
    if zoom > 1.01:
        h, w = image.shape[:2]
        cw = max(1, int(w / zoom))
        ch = max(1, int(h / zoom))
        x = max(0, (w - cw) // 2)
        y = max(0, (h - ch) // 2)
        image = image[y : y + ch, x : x + cw]
    resized = cv2.resize(image, (max(1, width), max(1, height)))
    ok, encoded = cv2.imencode(".png", resized)
    if not ok:
        raise IncidentError("Görüntü arayüze aktarılamadı.")
    return tk.PhotoImage(data=encoded.tobytes())


def _today() -> str:
    from datetime import date

    return date.today().isoformat()


def launch_incident_workspace() -> None:
    app = IncidentWorkspace()
    if app.ctx is None:
        return
    app.root.mainloop()
