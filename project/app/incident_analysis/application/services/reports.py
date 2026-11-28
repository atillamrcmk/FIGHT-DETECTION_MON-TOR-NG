from __future__ import annotations

import csv
import json
from pathlib import Path

from app.incident_analysis.application.services.timeline import TimelineService
from app.incident_analysis.domain.enums import REVIEW_TEXT_TR, ReviewStatus
from app.incident_analysis.domain.errors import IncidentError
from app.incident_analysis.infrastructure.storage.repository import IncidentRepository

SYSTEM_LIMITATIONS = [
    "Bu rapor otomatik gözlem ile operatör doğrulamasını ayırır. Hukuki veya disiplin kararı değildir.",
    "Kişi etiketleri olay içi geçici izlerdir. Yüz tanıma veya kalıcı kimlik profili yoktur.",
    "Algoritma skorları kalibre edilmiş doğruluk yüzdesi olarak sunulmaz.",
    "Yakınlık veya kutu çakışması tek başına fiziksel temas sayılmaz.",
    "ByteTrack ve BoT-SORT bu sürümde bağlı değildir. Takipçi centroid eşlemesidir.",
    "Ses tabanlı senkronizasyon yoktur.",
    "VideoMAE, SlowFast veya ST-GCN bağlı değildir. Yumruk, tekme veya itme otomatik üretilmez.",
    "Etiketli bir test kümesi üzerinde IDF1, HOTA veya F1 ölçülmemiştir.",
]


class ReportService:
    def __init__(self, repo: IncidentRepository, operator: str) -> None:
        self.repo = repo
        self.operator = operator
        self.timeline = TimelineService(repo)

    def build(self, incident_id: str) -> dict:
        incident = self.repo.get_incident(incident_id)
        if incident is None:
            raise IncidentError("Olay bulunamadı.")
        events = self.repo.list_events(incident_id)
        chronology = self.timeline.build(incident_id)
        confirmed = [event for event in events if event.review_status == ReviewStatus.CONFIRMED.value]
        pending = [event for event in events if event.review_status == ReviewStatus.PENDING.value]
        rejected = [event for event in events if event.review_status == ReviewStatus.REJECTED.value]
        uncertain = [
            event
            for event in events
            if event.review_status in {ReviewStatus.UNCERTAIN.value, ReviewStatus.INSUFFICIENT.value}
        ]
        annotations = self.repo.list_annotations(incident_id)
        report = {
            "incident": {
                "incident_id": incident.incident_id,
                "number": incident.number,
                "title": incident.title,
                "event_date": incident.event_date,
                "description": incident.description,
                "status": incident.status,
                "notes": incident.notes,
                "created_at": incident.created_at,
                "analysis_version": incident.analysis_version,
            },
            "sources": [
                {
                    "source_id": source.source_id,
                    "camera_id": source.camera_id,
                    "file_name": source.file_name,
                    "file_path": source.file_path,
                    "codec": source.codec,
                    "fps": source.fps,
                    "fps_is_fallback": source.fps_is_fallback,
                    "width": source.width,
                    "height": source.height,
                    "duration_ms": source.duration_ms,
                    "start_time_iso": source.start_time_iso,
                    "sync_state": source.sync_state,
                    "offset_ms": source.offset_ms if source.sync_state == "CONFIRMED" else None,
                    "health": source.health,
                    "health_detail": source.health_detail,
                    "sha256": source.sha256,
                    "time_basis": source.time_basis,
                    "stale_reason": source.stale_reason,
                }
                for source in self.repo.list_sources(incident_id)
            ],
            "synchronization": [
                {
                    "source_id": item.source_id,
                    "offset_ms": item.offset_ms,
                    "state": item.state,
                    "method": item.method,
                    "note": item.note,
                }
                for item in self.repo.list_offsets(incident_id)
            ],
            "confirmed_observations": [_event_dict(event) for event in confirmed],
            "pending_observations": [_event_dict(event) for event in pending],
            "rejected_observations": [_event_dict(event) for event in rejected],
            "uncertain_or_insufficient": [_event_dict(event) for event in uncertain],
            "chronology_warning": chronology["warning"],
            "relations": [
                {"event_id": event.event_id, "relations": event.relations}
                for event in events
                if event.relations
            ],
            "operator_annotations": [
                {
                    "event_id": item.get("event_id"),
                    "body": item.get("body"),
                    "action_label": item.get("action_label"),
                    "operator_name": item.get("operator_name"),
                    "created_at": item.get("created_at"),
                }
                for item in annotations
            ],
            "evidence": [
                {
                    "evidence_id": item.evidence_id,
                    "kind": item.kind,
                    "file_path": item.file_path,
                    "sha256": item.sha256,
                    "source_id": item.source_id,
                    "frame_index": item.frame_index,
                    "source_time_ms": item.source_time_ms,
                    "timeline_ms": item.timeline_ms,
                    "note": item.note,
                }
                for item in self.repo.list_evidence(incident_id)
            ],
            "models": incident.model_versions,
            "runs": [
                {
                    "run_id": run.run_id,
                    "status": run.status,
                    "model_id": run.model_id,
                    "tracker_name": run.tracker_name,
                    "device": run.device,
                    "stride": run.stride,
                    "frames_processed": run.frames_processed,
                    "frames_total": run.frames_total,
                    "error": run.error,
                }
                for run in self.repo.list_runs(incident_id)
            ],
            "operator": self.operator,
            "limitations": list(SYSTEM_LIMITATIONS),
            "summary": [_event_dict(event)["description"] for event in confirmed],
        }
        return report

    def write_json(self, incident_id: str, path: Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.build(incident_id), ensure_ascii=False, indent=2), encoding="utf-8")
        self.repo.audit(self.operator, "report.json", {"path": str(path)}, incident_id)
        return path

    def write_csv(self, incident_id: str, path: Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        report = self.build(incident_id)
        rows = (
            report["confirmed_observations"]
            + report["pending_observations"]
            + report["uncertain_or_insufficient"]
            + report["rejected_observations"]
        )
        with path.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=["event_id", "event_type", "review_status", "start_ms", "end_ms", "source_ids", "related_track_ids", "description"],
            )
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {
                        "event_id": row["event_id"],
                        "event_type": row["event_type"],
                        "review_status": row["review_status"],
                        "start_ms": row["start_ms"],
                        "end_ms": row["end_ms"],
                        "source_ids": " ".join(row["source_ids"]),
                        "related_track_ids": " ".join(row["related_track_ids"]),
                        "description": row["description"],
                    }
                )
        self.repo.audit(self.operator, "report.csv", {"path": str(path)}, incident_id)
        return path

    def write_pdf(self, incident_id: str, path: Path) -> Path:
        try:
            from fpdf import FPDF
        except ImportError as exc:
            raise IncidentError("PDF için fpdf2 kurulu değil. JSON çıktısı yazılabilir.") from exc
        regular, bold = _fonts()
        report = self.build(incident_id)
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=14)
        pdf.add_font("Body", "", str(regular))
        pdf.add_font("Body", "B", str(bold))
        pdf.add_page()
        _heading(pdf, "Olay inceleme raporu")
        incident = report["incident"]
        _body(
            pdf,
            f"{incident['number']} — {incident['title']}\nTarih: {incident['event_date']}\nDurum: {incident['status']}\n"
            f"Açıklama: {incident['description'] or '-'}\nOperatör notu: {incident['notes'] or '-'}",
        )
        _heading(pdf, "Video kaynakları")
        if not report["sources"]:
            _body(pdf, "Kayıtlı video kaynağı yok.")
        for source in report["sources"]:
            offset = "onaylı ofset yok" if source["offset_ms"] is None else f"onaylı ofset {source['offset_ms']} ms"
            _body(
                pdf,
                f"{source['camera_id']} {source['file_name']} | {source['width']}x{source['height']} | "
                f"{source['fps']} fps | {source['codec']} | {offset}\nSHA-256: {source['sha256']}\n"
                f"Sağlık: {source['health']} {source['health_detail']}",
            )
        _heading(pdf, "Operatör tarafından doğrulanan gözlemler")
        _body(pdf, "\n".join(report["summary"]) or "Doğrulanmış gözlem yok. Otomatik kayıtlar bu bölüme yazılmadı.")
        _heading(pdf, "İnceleme bekleyen bulgular")
        _body(pdf, "\n".join(item["description"] for item in report["pending_observations"]) or "Yok.")
        _heading(pdf, "Belirsiz veya değerlendirilemeyen aralıklar")
        _body(pdf, "\n".join(item["description"] for item in report["uncertain_or_insufficient"]) or "Yok.")
        _heading(pdf, "Operatör notları")
        if report["operator_annotations"]:
            lines = []
            for note in report["operator_annotations"]:
                extra = f" İfade: {note['action_label']}." if note.get("action_label") else ""
                lines.append(f"{note['operator_name']}: {note['body']}{extra}")
            _body(pdf, "\n".join(lines))
        else:
            _body(pdf, "Yok.")
        _heading(pdf, "Sistem sınırlamaları")
        _body(pdf, "\n".join(f"- {line}" for line in report["limitations"]))
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        pdf.output(str(path))
        self.repo.audit(self.operator, "report.pdf", {"path": str(path)}, incident_id)
        return path


def _event_dict(event) -> dict:
    quality = {}
    return {
        "event_id": event.event_id,
        "event_type": event.event_type,
        "start_ms": event.start_ms,
        "end_ms": event.end_ms,
        "source_ids": list(event.source_ids),
        "related_track_ids": list(event.related_track_ids),
        "description": event.description,
        "review_status": event.review_status,
        "review_status_tr": REVIEW_TEXT_TR.get(event.review_status, event.review_status),
        "evidence_refs": list(event.evidence_refs),
        "limitations": list(event.limitations),
        "relations": list(event.relations),
        "quality": quality,
    }


def _fonts() -> tuple[Path, Path]:
    regular_candidates = [Path(r"C:\Windows\Fonts\arial.ttf"), Path(r"C:\Windows\Fonts\segoeui.ttf")]
    bold_candidates = [Path(r"C:\Windows\Fonts\arialbd.ttf"), Path(r"C:\Windows\Fonts\segoeuib.ttf")]
    regular = next((path for path in regular_candidates if path.is_file()), None)
    if regular is None:
        raise IncidentError("PDF için Türkçe karakter destekleyen bir sistem fontu bulunamadı.")
    bold = next((path for path in bold_candidates if path.is_file()), regular)
    return regular, bold


def _heading(pdf, text: str) -> None:
    pdf.ln(2)
    pdf.set_font("Body", "B", 13)
    pdf.multi_cell(0, 7, text)
    pdf.ln(1)


def _body(pdf, text: str) -> None:
    pdf.set_font("Body", "", 10)
    pdf.multi_cell(0, 5, text)
    pdf.ln(1)
