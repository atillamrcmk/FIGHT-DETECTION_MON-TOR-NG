from __future__ import annotations

import os
import shutil
from datetime import datetime, timedelta
from pathlib import Path

from app.incident_analysis.configuration.settings import IncidentSettings
from app.incident_analysis.domain.entities import Incident, VideoSource
from app.incident_analysis.domain.enums import SyncState, VideoHealth
from app.incident_analysis.domain.errors import IncidentError
from app.incident_analysis.infrastructure.clock import now_iso
from app.incident_analysis.infrastructure.storage.repository import IncidentRepository
from app.incident_analysis.infrastructure.video.probe import probe_video, sha256_file


class IncidentService:
    def __init__(self, repo: IncidentRepository, settings: IncidentSettings, operator: str) -> None:
        self.repo = repo
        self.settings = settings
        self.operator = operator.strip()

    def _require_operator(self) -> None:
        if not self.operator:
            raise IncidentError("Operatör adı gerekli.")

    def create(self, *, title: str, event_date: str, description: str = "", number: str = "", notes: str = "") -> Incident:
        self._require_operator()
        if not title.strip():
            raise IncidentError("Olay başlığı gerekli.")
        if not event_date.strip():
            raise IncidentError("Olay tarihi gerekli.")
        with self.repo.transaction():
            incident_id = self.repo.allocate_incident_id()
            public_number = number.strip() or incident_id
            now = now_iso()
            item = Incident(
                incident_id=incident_id,
                number=public_number,
                title=title.strip(),
                event_date=event_date.strip(),
                description=description.strip(),
                status="OPEN",
                notes=notes.strip(),
                created_at=now,
                updated_at=now,
                analysis_version=self.settings.analysis_version,
                model_versions={},
                archived_at=None,
            )
            self.repo.create_incident(item)
            self.repo.audit(self.operator, "incident.create", {"number": public_number, "title": item.title}, incident_id)
        created = self.repo.get_incident(incident_id)
        if created is None:
            raise IncidentError("Olay kaydı okunamadı.")
        return created

    def save_notes(self, incident_id: str, notes: str, description: str | None = None) -> None:
        self._require_operator()
        fields: dict = {"notes": notes}
        if description is not None:
            fields["description"] = description
        if self.repo.get_incident(incident_id) is None:
            raise IncidentError("Olay bulunamadı.")
        self.repo.update_incident_fields(incident_id, **fields)
        self.repo.audit(self.operator, "incident.save", {"fields": list(fields)}, incident_id)

    def archive(self, incident_id: str) -> None:
        self._require_operator()
        self.repo.update_incident_fields(incident_id, status="ARCHIVED", archived_at=now_iso())
        self.repo.audit(self.operator, "incident.archive", {}, incident_id)

    def set_status(self, incident_id: str, status: str) -> None:
        self._require_operator()
        if status not in {"OPEN", "IN_REVIEW", "ARCHIVED"}:
            raise IncidentError("Geçersiz inceleme durumu.")
        archived_at = now_iso() if status == "ARCHIVED" else None
        self.repo.update_incident_fields(incident_id, status=status, archived_at=archived_at)
        self.repo.audit(self.operator, "incident.status", {"status": status}, incident_id)

    def retention_candidates(self, days: int | None = None) -> list[Incident]:
        window = self.settings.retention_days if days is None else days
        if window <= 0:
            return []
        cutoff = datetime.now().astimezone() - timedelta(days=window)
        found = []
        for item in self.repo.list_incidents():
            if item.status != "ARCHIVED":
                continue
            try:
                created = datetime.fromisoformat(item.created_at)
            except ValueError:
                continue
            if created <= cutoff:
                found.append(item)
        return found

    def delete(self, incident_id: str) -> None:
        """Türetilmiş dosyaları siler. Orijinal videolara dokunmaz."""

        self._require_operator()
        incident = self.repo.get_incident(incident_id)
        if incident is None:
            raise IncidentError("Olay bulunamadı.")
        originals = [source.file_path for source in self.repo.list_sources(incident_id)]
        self.repo.audit(
            self.operator,
            "incident.delete",
            {"originals_kept": originals, "note": "Orijinal video dosyaları silinmedi."},
            incident_id,
        )
        self.repo.delete_incident_records(incident_id)
        folder = self.settings.data_dir / incident_id
        if folder.exists():
            for path in folder.rglob("*"):
                if path.is_file():
                    _wipe_file(path)
            shutil.rmtree(folder, ignore_errors=True)

    def export_metadata(self, incident_id: str, destination: Path) -> Path:
        import json

        incident = self.repo.get_incident(incident_id)
        if incident is None:
            raise IncidentError("Olay bulunamadı.")
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "incident": incident.__dict__,
            "sources": [source.__dict__ for source in self.repo.list_sources(incident_id)],
            "note": "Orijinal video baytları bu pakete konmaz.",
        }
        destination.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        self.repo.audit(self.operator, "incident.export", {"path": str(destination)}, incident_id)
        return destination


class VideoSourceService:
    def __init__(self, repo: IncidentRepository, operator: str) -> None:
        self.repo = repo
        self.operator = operator.strip()

    def add_path(self, incident_id: str, path: Path, camera_id: str | None = None) -> VideoSource:
        if self.repo.get_incident(incident_id) is None:
            raise IncidentError("Olay bulunamadı.")
        path = Path(path).expanduser().resolve()
        before = sha256_file(path) if path.is_file() else ""
        probed = probe_video(path)
        if path.is_file() and sha256_file(path) != before:
            raise IncidentError("Video incelenirken dosya değişti. Kayıt yapılmadı.")
        with self.repo.transaction():
            current = self.repo.list_sources(incident_id)
            if any(Path(source.file_path) == path for source in current):
                raise IncidentError("Bu dosya olaya zaten ekli.")
            source_id = self.repo.allocate_source_id(incident_id)
            camera = (camera_id or f"CAM-{len(current) + 1:02d}").strip()
            item = VideoSource(
                source_id=source_id,
                incident_id=incident_id,
                camera_id=camera,
                file_name=path.name,
                file_path=str(path),
                container=probed.container,
                codec=probed.codec,
                fps=probed.fps,
                fps_is_fallback=probed.fps_is_fallback,
                width=probed.width,
                height=probed.height,
                frame_count=probed.frame_count,
                duration_ms=probed.duration_ms,
                start_time_iso=probed.start_time_iso,
                end_time_iso=None,
                health=probed.health,
                health_detail=probed.health_detail,
                sha256=probed.sha256,
                integrity_checked_at=now_iso(),
                sync_state=SyncState.UNKNOWN.value,
                offset_ms=None,
                time_basis=probed.time_basis,
                stale_reason=None,
                created_at=now_iso(),
            )
            self.repo.insert_source(item)
            self.repo.audit(
                self.operator,
                "video.add",
                {"source_id": source_id, "health": probed.health, "sha256": probed.sha256},
                incident_id,
            )
        if probed.health in {VideoHealth.CORRUPT.value, VideoHealth.UNSUPPORTED.value, VideoHealth.MISSING.value}:
            return item
        return item

    def set_camera_id(self, source_id: str, camera_id: str) -> None:
        if not camera_id.strip():
            raise IncidentError("Kamera kimliği boş olamaz.")
        self.repo.update_source(source_id, camera_id=camera_id.strip())
        source = self.repo.get_source(source_id)
        self.repo.audit(self.operator, "video.camera", {"source_id": source_id, "camera_id": camera_id}, None if source is None else source.incident_id)

    def recheck_integrity(self, incident_id: str) -> list[str]:
        messages = []
        for source in self.repo.list_sources(incident_id):
            path = Path(source.file_path)
            if not path.is_file():
                self.repo.update_source(
                    source.source_id,
                    health=VideoHealth.MISSING.value,
                    stale_reason="Kaynak dosya bulunamadı.",
                    integrity_checked_at=now_iso(),
                )
                messages.append(f"{source.camera_id}: dosya yok")
                continue
            digest = sha256_file(path)
            if digest != source.sha256:
                self.repo.update_source(
                    source.source_id,
                    stale_reason="Kaynak dosyanın SHA-256 değeri kayıtlı özetten farklı.",
                    integrity_checked_at=now_iso(),
                )
                messages.append(f"{source.camera_id}: dosya değişmiş")
            else:
                self.repo.update_source(source.source_id, integrity_checked_at=now_iso(), stale_reason=None)
        if messages:
            self.repo.audit(self.operator, "video.integrity_warning", {"messages": messages}, incident_id)
        return messages

    def acknowledge_change(self, source_id: str) -> None:
        source = self.repo.get_source(source_id)
        if source is None:
            raise IncidentError("Video kaynağı bulunamadı.")
        path = Path(source.file_path)
        if not path.is_file():
            raise IncidentError("Dosya bulunamadı. Onaylanamadı.")
        digest = sha256_file(path)
        previous = source.sha256
        self.repo.update_source(source.source_id, sha256=digest, stale_reason=None, integrity_checked_at=now_iso())
        self.repo.audit(
            self.operator,
            "video.integrity_ack",
            {"source_id": source_id, "previous_sha256": previous, "sha256": digest},
            source.incident_id,
        )


def _wipe_file(path: Path) -> None:
    try:
        size = path.stat().st_size
        with path.open("r+b") as handle:
            remaining = size
            while remaining > 0:
                chunk = min(1024 * 1024, remaining)
                handle.write(b"\x00" * chunk)
                remaining -= chunk
            handle.flush()
            os.fsync(handle.fileno())
        path.unlink()
    except OSError:
        try:
            path.unlink()
        except OSError:
            pass
