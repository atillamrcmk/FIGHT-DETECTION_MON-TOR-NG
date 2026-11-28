from __future__ import annotations

from datetime import date
from pathlib import Path

from app.incident_analysis.application.context import open_context
from app.incident_analysis.configuration.settings import IncidentSettings


def import_alert_clip(
    clip_path: str,
    operator_name: str,
    incident_id: str | None = None,
    settings: IncidentSettings | None = None,
) -> str:
    """Canlı modun kaydettiği klibi olay incelemesine ekler. Orijinal klibi değiştirmez."""

    path = Path(clip_path).expanduser().resolve()
    context = open_context(operator_name, settings)
    try:
        if incident_id is None:
            incident = context.incidents.create(
                title="Alarm klibi",
                event_date=date.today().isoformat(),
                description="Canlı analiz klibinden aktarıldı.",
            )
            incident_id = incident.incident_id
        context.videos.add_path(incident_id, path)
        context.repo.audit(operator_name, "import_alert_clip", {"path": str(path)}, incident_id)
        return incident_id
    finally:
        context.close()
