from __future__ import annotations

from dataclasses import dataclass

from app.incident_analysis.application.services.analysis_job import AnalysisJobService
from app.incident_analysis.application.services.evidence import EvidenceService
from app.incident_analysis.application.services.incidents import IncidentService, VideoSourceService
from app.incident_analysis.application.services.reports import ReportService
from app.incident_analysis.application.services.review import EventReviewService, TrackReviewService
from app.incident_analysis.application.services.sync_service import VideoSynchronizationService
from app.incident_analysis.application.services.timeline import TimelineService
from app.incident_analysis.configuration.settings import IncidentSettings
from app.incident_analysis.domain.errors import IncidentError
from app.incident_analysis.infrastructure.storage.repository import IncidentRepository


@dataclass
class AppContext:
    settings: IncidentSettings
    repo: IncidentRepository
    operator: str
    incidents: IncidentService
    videos: VideoSourceService
    sync: VideoSynchronizationService
    tracks: TrackReviewService
    events: EventReviewService
    timeline: TimelineService
    evidence: EvidenceService
    reports: ReportService
    jobs: AnalysisJobService

    def close(self) -> None:
        self.repo.close()


def open_context(operator: str, settings: IncidentSettings | None = None) -> AppContext:
    name = (operator or "").strip()
    if not name:
        raise IncidentError("Operatör adı gerekli.")
    settings = settings or IncidentSettings.load()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    repo = IncidentRepository(settings.db_path)
    return AppContext(
        settings=settings,
        repo=repo,
        operator=name,
        incidents=IncidentService(repo, settings, name),
        videos=VideoSourceService(repo, name),
        sync=VideoSynchronizationService(repo, name),
        tracks=TrackReviewService(repo, name),
        events=EventReviewService(repo, name),
        timeline=TimelineService(repo),
        evidence=EvidenceService(repo, settings, name),
        reports=ReportService(repo, name),
        jobs=AnalysisJobService(repo, settings, name),
    )
