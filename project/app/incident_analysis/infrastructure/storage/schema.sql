CREATE TABLE IF NOT EXISTS schema_migrations (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS incidents (
    incident_id TEXT PRIMARY KEY,
    number TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    event_date TEXT NOT NULL,
    description TEXT NOT NULL,
    status TEXT NOT NULL,
    notes TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    analysis_version TEXT NOT NULL,
    model_versions_json TEXT NOT NULL,
    archived_at TEXT
);

CREATE TABLE IF NOT EXISTS video_sources (
    source_id TEXT PRIMARY KEY,
    incident_id TEXT NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    camera_id TEXT NOT NULL,
    file_name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    container TEXT NOT NULL,
    codec TEXT NOT NULL,
    fps REAL NOT NULL,
    fps_is_fallback INTEGER NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    frame_count INTEGER NOT NULL,
    duration_ms INTEGER NOT NULL,
    start_time_iso TEXT,
    end_time_iso TEXT,
    health TEXT NOT NULL,
    health_detail TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    integrity_checked_at TEXT,
    sync_state TEXT NOT NULL,
    offset_ms INTEGER,
    time_basis TEXT NOT NULL,
    stale_reason TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS synchronization_offsets (
    offset_id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id TEXT NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    source_id TEXT NOT NULL REFERENCES video_sources(source_id) ON DELETE CASCADE,
    offset_ms INTEGER NOT NULL,
    state TEXT NOT NULL,
    method TEXT NOT NULL,
    reference_source_id TEXT,
    note TEXT NOT NULL,
    created_at TEXT NOT NULL,
    operator_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS local_tracks (
    row_id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id TEXT NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    source_id TEXT NOT NULL REFERENCES video_sources(source_id) ON DELETE CASCADE,
    local_track_id INTEGER NOT NULL,
    person_label TEXT NOT NULL,
    first_frame INTEGER NOT NULL,
    last_frame INTEGER NOT NULL,
    first_time_ms INTEGER NOT NULL,
    last_time_ms INTEGER NOT NULL,
    quality_json TEXT NOT NULL,
    ambiguity INTEGER NOT NULL,
    UNIQUE (incident_id, source_id, local_track_id)
);

CREATE TABLE IF NOT EXISTS reviewed_track_groups (
    group_id TEXT PRIMARY KEY,
    incident_id TEXT NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    label TEXT NOT NULL,
    note TEXT NOT NULL,
    created_at TEXT NOT NULL,
    operator_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS reviewed_track_group_members (
    group_id TEXT NOT NULL REFERENCES reviewed_track_groups(group_id) ON DELETE CASCADE,
    local_track_row_id INTEGER NOT NULL REFERENCES local_tracks(row_id) ON DELETE CASCADE,
    PRIMARY KEY (group_id, local_track_row_id)
);

CREATE TABLE IF NOT EXISTS analysis_runs (
    run_id TEXT PRIMARY KEY,
    incident_id TEXT NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    status TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    model_id TEXT NOT NULL,
    tracker_name TEXT NOT NULL,
    device TEXT NOT NULL,
    stride INTEGER NOT NULL,
    frames_processed INTEGER NOT NULL,
    frames_total INTEGER NOT NULL,
    error TEXT NOT NULL,
    config_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS observations (
    observation_id TEXT PRIMARY KEY,
    incident_id TEXT NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    source_id TEXT NOT NULL,
    observation_type TEXT NOT NULL,
    start_ms INTEGER NOT NULL,
    end_ms INTEGER NOT NULL,
    start_frame INTEGER NOT NULL,
    end_frame INTEGER NOT NULL,
    track_refs_json TEXT NOT NULL,
    description TEXT NOT NULL,
    review_status TEXT NOT NULL,
    quality_json TEXT NOT NULL,
    limitations_json TEXT NOT NULL,
    analysis_run_id TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS incident_events (
    event_id TEXT PRIMARY KEY,
    incident_id TEXT NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    event_type TEXT NOT NULL,
    start_ms INTEGER NOT NULL,
    end_ms INTEGER NOT NULL,
    source_ids_json TEXT NOT NULL,
    related_track_ids_json TEXT NOT NULL,
    description TEXT NOT NULL,
    review_status TEXT NOT NULL,
    evidence_refs_json TEXT NOT NULL,
    limitations_json TEXT NOT NULL,
    relations_json TEXT NOT NULL,
    analysis_run_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evidence_items (
    evidence_id TEXT PRIMARY KEY,
    incident_id TEXT NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    event_id TEXT,
    kind TEXT NOT NULL,
    file_path TEXT NOT NULL,
    source_id TEXT NOT NULL,
    frame_index INTEGER,
    source_time_ms INTEGER,
    timeline_ms INTEGER,
    sha256 TEXT NOT NULL,
    note TEXT NOT NULL,
    created_at TEXT NOT NULL,
    operator_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS operator_annotations (
    annotation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id TEXT NOT NULL REFERENCES incidents(incident_id) ON DELETE CASCADE,
    event_id TEXT,
    body TEXT NOT NULL,
    action_label TEXT,
    operator_name TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id TEXT,
    at TEXT NOT NULL,
    operator_name TEXT NOT NULL,
    action TEXT NOT NULL,
    detail_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS frame_tracks (
    incident_id TEXT NOT NULL,
    source_id TEXT NOT NULL,
    frame_index INTEGER NOT NULL,
    time_ms INTEGER NOT NULL,
    local_track_id INTEGER NOT NULL,
    person_label TEXT NOT NULL,
    x1 REAL NOT NULL,
    y1 REAL NOT NULL,
    x2 REAL NOT NULL,
    y2 REAL NOT NULL,
    keypoints_json TEXT,
    PRIMARY KEY (incident_id, source_id, frame_index, local_track_id)
);

CREATE TABLE IF NOT EXISTS pts_index (
    source_id TEXT NOT NULL,
    frame_index INTEGER NOT NULL,
    time_ms INTEGER NOT NULL,
    PRIMARY KEY (source_id, frame_index)
);

CREATE TABLE IF NOT EXISTS review_ops (
    op_id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id TEXT NOT NULL,
    op_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    undone INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    operator_name TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sources_incident ON video_sources(incident_id);
CREATE INDEX IF NOT EXISTS idx_events_incident ON incident_events(incident_id, start_ms);
CREATE INDEX IF NOT EXISTS idx_obs_incident ON observations(incident_id, start_ms);
CREATE INDEX IF NOT EXISTS idx_pts_time ON pts_index(source_id, time_ms);
CREATE INDEX IF NOT EXISTS idx_frame_tracks_lookup ON frame_tracks(source_id, frame_index);
