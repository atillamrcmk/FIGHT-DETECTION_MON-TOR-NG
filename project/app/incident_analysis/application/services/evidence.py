from __future__ import annotations

from pathlib import Path

from app.incident_analysis.configuration.settings import IncidentSettings
from app.incident_analysis.domain.entities import EvidenceItem
from app.incident_analysis.domain.errors import IncidentError
from app.incident_analysis.infrastructure.clock import now_iso
from app.incident_analysis.infrastructure.storage.repository import IncidentRepository
from app.incident_analysis.infrastructure.video.probe import sha256_file


class EvidenceService:
    def __init__(self, repo: IncidentRepository, settings: IncidentSettings, operator: str) -> None:
        self.repo = repo
        self.settings = settings
        self.operator = operator

    def save_image(
        self,
        incident_id: str,
        source_id: str,
        frame_bgr,
        *,
        kind: str,
        frame_index: int | None,
        source_time_ms: int | None,
        timeline_ms: int | None,
        event_id: str | None = None,
        note: str = "",
    ) -> EvidenceItem:
        import cv2

        if kind not in {"raw_frame", "annotated_frame"}:
            raise IncidentError("Görüntü türü raw_frame veya annotated_frame olmalıdır.")
        folder = self.settings.data_dir / incident_id / "evidence"
        folder.mkdir(parents=True, exist_ok=True)
        evidence_id = self.repo.allocate_evidence_id(incident_id)
        path = folder / f"{evidence_id}_{kind}.png"
        if not cv2.imwrite(str(path), frame_bgr):
            raise IncidentError("Görüntü yazılamadı.")
        item = EvidenceItem(
            evidence_id=evidence_id,
            incident_id=incident_id,
            event_id=event_id,
            kind=kind,
            file_path=str(path),
            source_id=source_id,
            frame_index=frame_index,
            source_time_ms=source_time_ms,
            timeline_ms=timeline_ms,
            sha256=sha256_file(path),
            note=note,
            created_at=now_iso(),
            operator_name=self.operator,
        )
        self.repo.insert_evidence(item)
        if event_id:
            event = self.repo.get_event(event_id)
            if event is not None:
                refs = list(event.evidence_refs)
                refs.append(evidence_id)
                from app.incident_analysis.infrastructure.storage.repository import _dumps

                self.repo.update_event(event_id, evidence_refs_json=_dumps(refs))
        self.repo.audit(self.operator, "evidence.save", {"evidence_id": evidence_id, "kind": kind}, incident_id)
        return item

    def export_clip(self, incident_id: str, source_id: str, start_frame: int, end_frame: int) -> EvidenceItem:
        import cv2

        source = self.repo.get_source(source_id)
        if source is None or source.incident_id != incident_id:
            raise IncidentError("Video kaynağı bulunamadı.")
        original = Path(source.file_path)
        if not original.is_file():
            raise IncidentError("Kaynak video bulunamadı.")
        before = sha256_file(original)
        if start_frame < 0 or end_frame < start_frame:
            raise IncidentError("Kesit aralığı geçersiz.")
        folder = self.settings.data_dir / incident_id / "evidence"
        folder.mkdir(parents=True, exist_ok=True)
        evidence_id = self.repo.allocate_evidence_id(incident_id)
        target = folder / f"{evidence_id}_clip.avi"
        capture = cv2.VideoCapture(str(original))
        if not capture.isOpened():
            capture.release()
            raise IncidentError("Kesit için video açılamadı.")
        fps = float(source.fps or capture.get(cv2.CAP_PROP_FPS) or 25.0)
        width = int(source.width or capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(source.height or capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        writer = cv2.VideoWriter(str(target), cv2.VideoWriter_fourcc(*"MJPG"), fps, (width, height))
        if not writer.isOpened():
            capture.release()
            raise IncidentError("Kesit dosyası oluşturulamadı.")
        capture.set(cv2.CAP_PROP_POS_FRAMES, start_frame)
        written = 0
        try:
            index = start_frame
            while index <= end_frame:
                ok, frame = capture.read()
                if not ok or frame is None:
                    break
                if frame.shape[1] != width or frame.shape[0] != height:
                    frame = cv2.resize(frame, (width, height))
                writer.write(frame)
                written += 1
                index += 1
        finally:
            writer.release()
            capture.release()
        after = sha256_file(original)
        if after != before:
            raise IncidentError("Kesit yazılırken orijinal dosya değişti. Bu beklenen bir durum değil.")
        if written == 0:
            target.unlink(missing_ok=True)
            raise IncidentError("Seçilen aralıktan kare okunamadı.")
        item = EvidenceItem(
            evidence_id=evidence_id,
            incident_id=incident_id,
            event_id=None,
            kind="clip",
            file_path=str(target),
            source_id=source_id,
            frame_index=start_frame,
            source_time_ms=None,
            timeline_ms=None,
            sha256=sha256_file(target),
            note=f"Kare {start_frame}-{end_frame}. Orijinal dosya değiştirilmedi.",
            created_at=now_iso(),
            operator_name=self.operator,
        )
        self.repo.insert_evidence(item)
        self.repo.audit(self.operator, "evidence.clip", {"evidence_id": evidence_id, "frames": written}, incident_id)
        return item
