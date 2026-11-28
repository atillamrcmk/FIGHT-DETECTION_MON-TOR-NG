from __future__ import annotations

from dataclasses import dataclass

from app.incident_analysis.domain.enums import ReviewStatus
from app.incident_analysis.infrastructure.storage.repository import IncidentRepository
from app.incident_analysis.infrastructure.synchronization.math import source_time_to_incident


@dataclass
class ChronologyRow:
    event_id: str
    time_label: str
    incident_ms: int | None
    source_ms: int
    text: str
    source_ids: list[str]
    camera_ids: list[str]
    review_status: str
    needs_review: bool
    synced: bool
    event_type: str


class TimelineService:
    def __init__(self, repo: IncidentRepository) -> None:
        self.repo = repo

    def build(
        self,
        incident_id: str,
        *,
        camera_id: str | None = None,
        event_type: str | None = None,
        review_status: str | None = None,
    ) -> dict:
        sources = self.repo.list_sources(incident_id)
        by_id = {source.source_id: source for source in sources}
        confirmed = {
            source.source_id: source
            for source in sources
            if source.sync_state == "CONFIRMED" and source.offset_ms is not None
        }
        synced: list[ChronologyRow] = []
        unsynced: list[ChronologyRow] = []
        for event in self.repo.list_events(incident_id):
            if event_type and event.event_type != event_type:
                continue
            if review_status and event.review_status != review_status:
                continue
            cameras = [by_id[source_id].camera_id for source_id in event.source_ids if source_id in by_id]
            if camera_id and camera_id not in cameras:
                continue
            all_confirmed = bool(event.source_ids) and all(source_id in confirmed for source_id in event.source_ids)
            row_synced = False
            incident_ms = None
            if all_confirmed:
                offset = int(confirmed[event.source_ids[0]].offset_ms or 0)
                incident_ms = source_time_to_incident(event.start_ms, offset)
                row_synced = True
            row = ChronologyRow(
                event_id=event.event_id,
                time_label=_format_ms(incident_ms if incident_ms is not None else event.start_ms),
                incident_ms=incident_ms,
                source_ms=event.start_ms,
                text=event.description,
                source_ids=list(event.source_ids),
                camera_ids=cameras,
                review_status=event.review_status,
                needs_review=event.review_status == ReviewStatus.PENDING.value,
                synced=row_synced,
                event_type=event.event_type,
            )
            if row_synced:
                synced.append(row)
            else:
                unsynced.append(row)
        synced.sort(key=lambda item: (item.incident_ms if item.incident_ms is not None else 0, item.event_id))
        unsynced.sort(key=lambda item: (item.source_ids[0] if item.source_ids else "", item.source_ms))
        warning = ""
        if unsynced:
            warning = "Onaylı senkronu olmayan kayıtlar ortak saat çizelgesine konmadı."
        return {"synced": synced, "unsynced": unsynced, "warning": warning}


def _format_ms(value: int) -> str:
    sign = "-" if value < 0 else ""
    value = abs(int(value))
    total_seconds, millis = divmod(value, 1000)
    minutes, seconds = divmod(total_seconds, 60)
    return f"{sign}{minutes:02d}:{seconds:02d}.{millis:03d}"
