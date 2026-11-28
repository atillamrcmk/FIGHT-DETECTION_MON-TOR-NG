from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class Incident:
    incident_id: str
    number: str
    title: str
    event_date: str
    description: str
    status: str
    notes: str
    created_at: str
    updated_at: str
    analysis_version: str
    model_versions: dict[str, Any] = field(default_factory=dict)
    archived_at: Optional[str] = None


@dataclass
class VideoSource:
    source_id: str
    incident_id: str
    camera_id: str
    file_name: str
    file_path: str
    container: str
    codec: str
    fps: float
    fps_is_fallback: bool
    width: int
    height: int
    frame_count: int
    duration_ms: int
    start_time_iso: Optional[str]
    end_time_iso: Optional[str]
    health: str
    health_detail: str
    sha256: str
    integrity_checked_at: Optional[str]
    sync_state: str
    offset_ms: Optional[int]
    time_basis: str
    stale_reason: Optional[str]
    created_at: str


@dataclass
class SyncOffset:
    offset_id: int
    incident_id: str
    source_id: str
    offset_ms: int
    state: str
    method: str
    reference_source_id: Optional[str]
    note: str
    created_at: str
    operator_name: str


@dataclass
class LocalTrack:
    row_id: int
    incident_id: str
    source_id: str
    local_track_id: int
    person_label: str
    first_frame: int
    last_frame: int
    first_time_ms: int
    last_time_ms: int
    quality: dict[str, Any]
    ambiguity: bool


@dataclass
class TrackGroup:
    group_id: str
    incident_id: str
    label: str
    note: str
    member_row_ids: list[int]
    created_at: str
    operator_name: str


@dataclass
class Observation:
    observation_id: str
    incident_id: str
    source_id: str
    observation_type: str
    start_ms: int
    end_ms: int
    start_frame: int
    end_frame: int
    local_track_ids: list[int]
    description: str
    review_status: str
    quality: dict[str, Any]
    limitations: list[str]
    analysis_run_id: str


@dataclass
class IncidentEvent:
    event_id: str
    incident_id: str
    event_type: str
    start_ms: int
    end_ms: int
    source_ids: list[str]
    related_track_ids: list[str]
    description: str
    review_status: str
    evidence_refs: list[str]
    limitations: list[str]
    relations: list[dict[str, Any]]
    analysis_run_id: str
    created_at: str
    updated_at: str


@dataclass
class EvidenceItem:
    evidence_id: str
    incident_id: str
    event_id: Optional[str]
    kind: str
    file_path: str
    source_id: str
    frame_index: Optional[int]
    source_time_ms: Optional[int]
    timeline_ms: Optional[int]
    sha256: str
    note: str
    created_at: str
    operator_name: str


@dataclass
class AnalysisRun:
    run_id: str
    incident_id: str
    status: str
    started_at: str
    finished_at: Optional[str]
    model_id: str
    tracker_name: str
    device: str
    stride: int
    frames_processed: int
    frames_total: int
    error: str
    config: dict[str, Any]
