from __future__ import annotations

from datetime import datetime

from app.incident_analysis.domain.entities import SyncOffset, VideoSource
from app.incident_analysis.domain.enums import SyncState
from app.incident_analysis.domain.errors import IncidentError, SyncNotConfirmed
from app.incident_analysis.infrastructure.clock import now_iso
from app.incident_analysis.infrastructure.storage.repository import IncidentRepository
from app.incident_analysis.infrastructure.synchronization.math import (
    drift_ms,
    offset_from_marks,
    offset_from_start_times,
    visual_shift,
)


class VideoSynchronizationService:
    def __init__(self, repo: IncidentRepository, operator: str) -> None:
        self.repo = repo
        self.operator = operator

    def effective_offset_ms(self, source: VideoSource) -> int | None:
        if source.sync_state != SyncState.CONFIRMED.value or source.offset_ms is None:
            return None
        return int(source.offset_ms)

    def require_offset(self, source: VideoSource) -> int:
        value = self.effective_offset_ms(source)
        if value is None:
            raise SyncNotConfirmed(f"{source.camera_id} için onaylı zaman ofseti yok. Görüntüler ortak saate alınmadı.")
        return value

    def set_start_time(self, source_id: str, start_time_iso: str) -> None:
        datetime.fromisoformat(start_time_iso)
        self.repo.update_source(source_id, start_time_iso=start_time_iso)
        source = self.repo.get_source(source_id)
        self.repo.audit(self.operator, "sync.start_time", {"source_id": source_id, "start": start_time_iso}, None if source is None else source.incident_id)

    def propose_from_metadata(self, incident_id: str, source_id: str, reference_source_id: str) -> SyncOffset:
        source = self._source(incident_id, source_id)
        reference = self._source(incident_id, reference_source_id)
        if not source.start_time_iso or not reference.start_time_iso:
            return self._store(
                incident_id,
                source_id,
                reference_source_id,
                0,
                SyncState.INSUFFICIENT.value,
                "metadata",
                "Başlangıç zamanı metadata veya operatör girişi olarak yok. Ofset uygulanmadı.",
            )
        try:
            offset = offset_from_start_times(
                datetime.fromisoformat(reference.start_time_iso),
                datetime.fromisoformat(source.start_time_iso),
            )
        except ValueError as exc:
            raise IncidentError("Başlangıç zamanı okunamadı.") from exc
        return self._store(
            incident_id,
            source_id,
            reference_source_id,
            offset,
            SyncState.PROPOSED.value,
            "metadata",
            "Metadata başlangıç zamanından öneri. Onaylanmadan ortak saat kullanılmaz.",
        )

    def propose_from_marks(
        self,
        incident_id: str,
        source_id: str,
        source_time_ms: int,
        reference_source_id: str,
        reference_time_ms: int,
    ) -> SyncOffset:
        reference = self._source(incident_id, reference_source_id)
        reference_offset = self.effective_offset_ms(reference) or 0
        offset = offset_from_marks(reference_time_ms, source_time_ms, reference_offset)
        note = "Operatör işaret noktasından öneri. Onay gerekir."
        if self.effective_offset_ms(reference) is None:
            note += " Referans kameranın kendi ofseti onaylı değil; hesap referans saati 0 kabul edilerek yapıldı."
        return self._store(
            incident_id,
            source_id,
            reference_source_id,
            offset,
            SyncState.PROPOSED.value,
            "operator_marks",
            note,
        )

    def propose_manual_shift(
        self,
        incident_id: str,
        source_id: str,
        reference_source_id: str,
        offset_ms: int,
    ) -> SyncOffset:
        self._source(incident_id, source_id)
        self._source(incident_id, reference_source_id)
        return self._store(
            incident_id,
            source_id,
            reference_source_id,
            int(offset_ms),
            SyncState.PROPOSED.value,
            "manual_shift",
            "Operatörün girdiği kamera kaydırması. Onaylanmadan ortak saat kullanılmaz.",
        )

    def propose_from_visual(
        self,
        incident_id: str,
        source_id: str,
        reference_source_id: str,
        reference_signal: list[float],
        source_signal: list[float],
        sample_ms: int,
    ) -> SyncOffset:
        state, shift, corr, note = visual_shift(reference_signal, source_signal, sample_ms)
        mapped = SyncState.PROPOSED.value if state == "PROPOSED" and shift is not None else SyncState.INSUFFICIENT.value
        return self._store(
            incident_id,
            source_id,
            reference_source_id,
            0 if shift is None else shift,
            mapped,
            "visual_correlation",
            f"{note} Korelasyon={corr:.3f}. Bu değer doğruluk yüzdesi değildir.",
        )

    def confirm(self, offset_id: int) -> None:
        row = self.repo.get_offset(offset_id)
        if row is None:
            raise IncidentError("Senkron kaydı bulunamadı.")
        if row.state == SyncState.INSUFFICIENT.value:
            raise IncidentError("Yetersiz senkron önerisi onaylanamaz.")
        with self.repo.transaction():
            for item in self.repo.list_offsets(row.incident_id):
                if item.source_id == row.source_id and item.offset_id != row.offset_id and item.state == SyncState.CONFIRMED.value:
                    self.repo.set_offset_state(item.offset_id, "REPLACED")
            self.repo.set_offset_state(row.offset_id, SyncState.CONFIRMED.value)
            self.repo.update_source(row.source_id, sync_state=SyncState.CONFIRMED.value, offset_ms=row.offset_ms)
            self.repo.audit(
                self.operator,
                "sync.confirm",
                {"source_id": row.source_id, "offset_ms": row.offset_ms, "offset_id": row.offset_id},
                row.incident_id,
            )

    def reject(self, offset_id: int) -> None:
        row = self.repo.get_offset(offset_id)
        if row is None:
            raise IncidentError("Senkron kaydı bulunamadı.")
        self.repo.set_offset_state(offset_id, SyncState.REJECTED.value)
        source = self.repo.get_source(row.source_id)
        if source and source.sync_state != SyncState.CONFIRMED.value:
            self.repo.update_source(row.source_id, sync_state=SyncState.REJECTED.value, offset_ms=None)
        self.repo.audit(self.operator, "sync.reject", {"offset_id": offset_id}, row.incident_id)

    def record_drift(self, source_id: str, index: list[tuple[int, int]], fps: float) -> float:
        amount = drift_ms(index, fps)
        if amount >= 500 and fps > 0:
            source = self.repo.get_source(source_id)
            if source is None or "Ofset otomatik değiştirilmedi" in (source.health_detail or ""):
                return amount
            detail = (source.health_detail + " " if source.health_detail else "") + (
                f"PTS ile nominal FPS arasında {int(amount)} ms düzeyinde sapma var. Ofset otomatik değiştirilmedi."
            )
            self.repo.update_source(source_id, health_detail=detail.strip())
        return amount

    def _source(self, incident_id: str, source_id: str) -> VideoSource:
        source = self.repo.get_source(source_id)
        if source is None or source.incident_id != incident_id:
            raise IncidentError("Video kaynağı bu olaya ait değil.")
        return source

    def _store(
        self,
        incident_id: str,
        source_id: str,
        reference_source_id: str,
        offset_ms: int,
        state: str,
        method: str,
        note: str,
    ) -> SyncOffset:
        source = self._source(incident_id, source_id)
        with self.repo.transaction():
            new_id = self.repo.insert_offset(
                SyncOffset(
                    offset_id=0,
                    incident_id=incident_id,
                    source_id=source_id,
                    offset_ms=int(offset_ms),
                    state=state,
                    method=method,
                    reference_source_id=reference_source_id,
                    note=note,
                    created_at=now_iso(),
                    operator_name=self.operator,
                )
            )
            if source.sync_state != SyncState.CONFIRMED.value:
                self.repo.update_source(source_id, sync_state=state, offset_ms=None)
            self.repo.audit(
                self.operator,
                "sync.propose",
                {"source_id": source_id, "state": state, "offset_ms": offset_ms, "method": method},
                incident_id,
            )
        stored = self.repo.get_offset(new_id)
        if stored is None:
            raise IncidentError("Senkron önerisi kaydedilemedi.")
        return stored
