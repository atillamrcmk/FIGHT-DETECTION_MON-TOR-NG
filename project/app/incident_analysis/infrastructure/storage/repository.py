from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Optional

from app.incident_analysis.domain.entities import (
    AnalysisRun,
    EvidenceItem,
    Incident,
    IncidentEvent,
    LocalTrack,
    Observation,
    SyncOffset,
    TrackGroup,
    VideoSource,
)
from app.incident_analysis.infrastructure.clock import now_iso


def _dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def _loads(value: str | None, fallback: Any) -> Any:
    if not value:
        return fallback
    return json.loads(value)


class IncidentRepository:
    def __init__(self, db_path: Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.isolation_level = None
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._lock = threading.RLock()
        self._tx_depth = 0
        self._migrate()

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _migrate(self) -> None:
        script = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
        with self._lock:
            self._conn.executescript(script)
            found = self._conn.execute("SELECT 1 FROM schema_migrations WHERE version=1").fetchone()
            if found is None:
                self._conn.execute(
                    "INSERT INTO schema_migrations(version, applied_at) VALUES (1, ?)",
                    (now_iso(),),
                )

    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self._lock:
            self._tx_depth += 1
            began = self._tx_depth == 1
            try:
                if began:
                    self._conn.execute("BEGIN IMMEDIATE")
                yield
                if began:
                    self._conn.execute("COMMIT")
            except Exception:
                if began:
                    try:
                        self._conn.execute("ROLLBACK")
                    except sqlite3.Error:
                        pass
                raise
            finally:
                self._tx_depth -= 1

    def _next_code(self, prefix: str, values: list[str]) -> str:
        number = 0
        token = prefix + "-"
        for value in values:
            if not value.startswith(token):
                continue
            try:
                number = max(number, int(value.split("-", 1)[1]))
            except ValueError:
                continue
        return f"{prefix}-{number + 1:03d}"

    def audit(self, operator_name: str, action: str, detail: dict[str, Any], incident_id: str | None = None) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO audit_logs(incident_id, at, operator_name, action, detail_json) VALUES (?,?,?,?,?)",
                (incident_id, now_iso(), operator_name, action, _dumps(detail)),
            )

    def list_audit(self, incident_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            if incident_id is None:
                rows = self._conn.execute("SELECT * FROM audit_logs ORDER BY audit_id").fetchall()
            else:
                rows = self._conn.execute(
                    "SELECT * FROM audit_logs WHERE incident_id=? ORDER BY audit_id",
                    (incident_id,),
                ).fetchall()
        return [dict(row) for row in rows]

    def create_incident(self, item: Incident) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO incidents(
                    incident_id, number, title, event_date, description, status, notes,
                    created_at, updated_at, analysis_version, model_versions_json, archived_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    item.incident_id,
                    item.number,
                    item.title,
                    item.event_date,
                    item.description,
                    item.status,
                    item.notes,
                    item.created_at,
                    item.updated_at,
                    item.analysis_version,
                    _dumps(item.model_versions),
                    item.archived_at,
                ),
            )

    def allocate_incident_id(self) -> str:
        with self._lock:
            rows = self._conn.execute("SELECT incident_id FROM incidents").fetchall()
        return self._next_code("INC", [row[0] for row in rows])

    def allocate_event_id(self, incident_id: str) -> str:
        del incident_id
        with self._lock:
            rows = self._conn.execute("SELECT event_id FROM incident_events").fetchall()
        return self._next_code("EVT", [row[0] for row in rows])

    def allocate_observation_id(self, incident_id: str) -> str:
        del incident_id
        with self._lock:
            rows = self._conn.execute("SELECT observation_id FROM observations").fetchall()
        return self._next_code("OBS", [row[0] for row in rows])

    def allocate_evidence_id(self, incident_id: str) -> str:
        del incident_id
        with self._lock:
            rows = self._conn.execute("SELECT evidence_id FROM evidence_items").fetchall()
        return self._next_code("EVD", [row[0] for row in rows])

    def allocate_source_id(self, incident_id: str) -> str:
        del incident_id
        with self._lock:
            rows = self._conn.execute("SELECT source_id FROM video_sources").fetchall()
        return self._next_code("SRC", [row[0] for row in rows])

    def allocate_group_id(self, incident_id: str) -> str:
        del incident_id
        with self._lock:
            rows = self._conn.execute("SELECT group_id FROM reviewed_track_groups").fetchall()
        return self._next_code("GRP", [row[0] for row in rows])

    def allocate_run_id(self, incident_id: str) -> str:
        del incident_id
        with self._lock:
            rows = self._conn.execute("SELECT run_id FROM analysis_runs").fetchall()
        return self._next_code("RUN", [row[0] for row in rows])

    def next_person_label(self, incident_id: str) -> str:
        with self._lock:
            rows = self._conn.execute(
                "SELECT person_label FROM local_tracks WHERE incident_id=?",
                (incident_id,),
            ).fetchall()
        number = 0
        for row in rows:
            label = str(row[0])
            if label.startswith("P-"):
                try:
                    number = max(number, int(label[2:]))
                except ValueError:
                    continue
        return f"P-{number + 1:03d}"

    def get_incident(self, incident_id: str) -> Optional[Incident]:
        with self._lock:
            row = self._conn.execute("SELECT * FROM incidents WHERE incident_id=?", (incident_id,)).fetchone()
        return None if row is None else self._incident(row)

    def list_incidents(self) -> list[Incident]:
        with self._lock:
            rows = self._conn.execute("SELECT * FROM incidents ORDER BY created_at DESC").fetchall()
        return [self._incident(row) for row in rows]

    def update_incident_fields(self, incident_id: str, **fields: Any) -> None:
        allowed = {"number", "title", "event_date", "description", "status", "notes", "archived_at", "model_versions_json"}
        sets = []
        values: list[Any] = []
        for key, value in fields.items():
            if key not in allowed:
                raise KeyError(key)
            sets.append(f"{key}=?")
            values.append(value)
        sets.append("updated_at=?")
        values.append(now_iso())
        values.append(incident_id)
        with self._lock:
            self._conn.execute(f"UPDATE incidents SET {', '.join(sets)} WHERE incident_id=?", values)

    def _incident(self, row: sqlite3.Row) -> Incident:
        return Incident(
            incident_id=row["incident_id"],
            number=row["number"],
            title=row["title"],
            event_date=row["event_date"],
            description=row["description"],
            status=row["status"],
            notes=row["notes"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            analysis_version=row["analysis_version"],
            model_versions=_loads(row["model_versions_json"], {}),
            archived_at=row["archived_at"],
        )

    def insert_source(self, item: VideoSource) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO video_sources(
                    source_id, incident_id, camera_id, file_name, file_path, container, codec,
                    fps, fps_is_fallback, width, height, frame_count, duration_ms, start_time_iso,
                    end_time_iso, health, health_detail, sha256, integrity_checked_at, sync_state,
                    offset_ms, time_basis, stale_reason, created_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    item.source_id,
                    item.incident_id,
                    item.camera_id,
                    item.file_name,
                    item.file_path,
                    item.container,
                    item.codec,
                    item.fps,
                    int(item.fps_is_fallback),
                    item.width,
                    item.height,
                    item.frame_count,
                    item.duration_ms,
                    item.start_time_iso,
                    item.end_time_iso,
                    item.health,
                    item.health_detail,
                    item.sha256,
                    item.integrity_checked_at,
                    item.sync_state,
                    item.offset_ms,
                    item.time_basis,
                    item.stale_reason,
                    item.created_at,
                ),
            )

    def list_sources(self, incident_id: str) -> list[VideoSource]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM video_sources WHERE incident_id=? ORDER BY created_at",
                (incident_id,),
            ).fetchall()
        return [self._source(row) for row in rows]

    def get_source(self, source_id: str) -> Optional[VideoSource]:
        with self._lock:
            row = self._conn.execute("SELECT * FROM video_sources WHERE source_id=?", (source_id,)).fetchone()
        return None if row is None else self._source(row)

    def update_source(self, source_id: str, **fields: Any) -> None:
        allowed = {
            "camera_id",
            "start_time_iso",
            "end_time_iso",
            "health",
            "health_detail",
            "sha256",
            "integrity_checked_at",
            "sync_state",
            "offset_ms",
            "time_basis",
            "stale_reason",
            "fps",
            "fps_is_fallback",
            "duration_ms",
            "frame_count",
        }
        sets = []
        values: list[Any] = []
        for key, value in fields.items():
            if key not in allowed:
                raise KeyError(key)
            if key == "fps_is_fallback":
                value = int(bool(value))
            sets.append(f"{key}=?")
            values.append(value)
        values.append(source_id)
        with self._lock:
            self._conn.execute(f"UPDATE video_sources SET {', '.join(sets)} WHERE source_id=?", values)

    def _source(self, row: sqlite3.Row) -> VideoSource:
        return VideoSource(
            source_id=row["source_id"],
            incident_id=row["incident_id"],
            camera_id=row["camera_id"],
            file_name=row["file_name"],
            file_path=row["file_path"],
            container=row["container"],
            codec=row["codec"],
            fps=float(row["fps"]),
            fps_is_fallback=bool(row["fps_is_fallback"]),
            width=int(row["width"]),
            height=int(row["height"]),
            frame_count=int(row["frame_count"]),
            duration_ms=int(row["duration_ms"]),
            start_time_iso=row["start_time_iso"],
            end_time_iso=row["end_time_iso"],
            health=row["health"],
            health_detail=row["health_detail"],
            sha256=row["sha256"],
            integrity_checked_at=row["integrity_checked_at"],
            sync_state=row["sync_state"],
            offset_ms=None if row["offset_ms"] is None else int(row["offset_ms"]),
            time_basis=row["time_basis"],
            stale_reason=row["stale_reason"],
            created_at=row["created_at"],
        )

    def insert_offset(self, item: SyncOffset) -> int:
        with self._lock:
            cursor = self._conn.execute(
                """
                INSERT INTO synchronization_offsets(
                    incident_id, source_id, offset_ms, state, method, reference_source_id, note, created_at, operator_name
                ) VALUES (?,?,?,?,?,?,?,?,?)
                """,
                (
                    item.incident_id,
                    item.source_id,
                    item.offset_ms,
                    item.state,
                    item.method,
                    item.reference_source_id,
                    item.note,
                    item.created_at,
                    item.operator_name,
                ),
            )
            return int(cursor.lastrowid)

    def list_offsets(self, incident_id: str) -> list[SyncOffset]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM synchronization_offsets WHERE incident_id=? ORDER BY offset_id",
                (incident_id,),
            ).fetchall()
        return [self._offset(row) for row in rows]

    def get_offset(self, offset_id: int) -> Optional[SyncOffset]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM synchronization_offsets WHERE offset_id=?",
                (offset_id,),
            ).fetchone()
        return None if row is None else self._offset(row)

    def set_offset_state(self, offset_id: int, state: str) -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE synchronization_offsets SET state=? WHERE offset_id=?",
                (state, offset_id),
            )

    def _offset(self, row: sqlite3.Row) -> SyncOffset:
        return SyncOffset(
            offset_id=int(row["offset_id"]),
            incident_id=row["incident_id"],
            source_id=row["source_id"],
            offset_ms=int(row["offset_ms"]),
            state=row["state"],
            method=row["method"],
            reference_source_id=row["reference_source_id"],
            note=row["note"],
            created_at=row["created_at"],
            operator_name=row["operator_name"],
        )

    def upsert_track(self, item: LocalTrack) -> int:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO local_tracks(
                    incident_id, source_id, local_track_id, person_label, first_frame, last_frame,
                    first_time_ms, last_time_ms, quality_json, ambiguity
                ) VALUES (?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(incident_id, source_id, local_track_id) DO UPDATE SET
                    last_frame=excluded.last_frame,
                    last_time_ms=excluded.last_time_ms,
                    quality_json=excluded.quality_json,
                    ambiguity=excluded.ambiguity
                """,
                (
                    item.incident_id,
                    item.source_id,
                    item.local_track_id,
                    item.person_label,
                    item.first_frame,
                    item.last_frame,
                    item.first_time_ms,
                    item.last_time_ms,
                    _dumps(item.quality),
                    int(item.ambiguity),
                ),
            )
            row = self._conn.execute(
                """
                SELECT row_id FROM local_tracks
                WHERE incident_id=? AND source_id=? AND local_track_id=?
                """,
                (item.incident_id, item.source_id, item.local_track_id),
            ).fetchone()
        return int(row[0])

    def list_tracks(self, incident_id: str, source_id: str | None = None) -> list[LocalTrack]:
        with self._lock:
            if source_id is None:
                rows = self._conn.execute(
                    "SELECT * FROM local_tracks WHERE incident_id=? ORDER BY source_id, local_track_id",
                    (incident_id,),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """
                    SELECT * FROM local_tracks
                    WHERE incident_id=? AND source_id=?
                    ORDER BY local_track_id
                    """,
                    (incident_id, source_id),
                ).fetchall()
        return [self._track(row) for row in rows]

    def get_track(self, row_id: int) -> Optional[LocalTrack]:
        with self._lock:
            row = self._conn.execute("SELECT * FROM local_tracks WHERE row_id=?", (row_id,)).fetchone()
        return None if row is None else self._track(row)

    def _track(self, row: sqlite3.Row) -> LocalTrack:
        return LocalTrack(
            row_id=int(row["row_id"]),
            incident_id=row["incident_id"],
            source_id=row["source_id"],
            local_track_id=int(row["local_track_id"]),
            person_label=row["person_label"],
            first_frame=int(row["first_frame"]),
            last_frame=int(row["last_frame"]),
            first_time_ms=int(row["first_time_ms"]),
            last_time_ms=int(row["last_time_ms"]),
            quality=_loads(row["quality_json"], {}),
            ambiguity=bool(row["ambiguity"]),
        )

    def insert_group(self, item: TrackGroup) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO reviewed_track_groups(group_id, incident_id, label, note, created_at, operator_name)
                VALUES (?,?,?,?,?,?)
                """,
                (item.group_id, item.incident_id, item.label, item.note, item.created_at, item.operator_name),
            )
            self._conn.executemany(
                "INSERT INTO reviewed_track_group_members(group_id, local_track_row_id) VALUES (?,?)",
                [(item.group_id, row_id) for row_id in item.member_row_ids],
            )

    def delete_group(self, group_id: str) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM reviewed_track_groups WHERE group_id=?", (group_id,))

    def list_groups(self, incident_id: str) -> list[TrackGroup]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM reviewed_track_groups WHERE incident_id=? ORDER BY created_at",
                (incident_id,),
            ).fetchall()
            groups = []
            for row in rows:
                members = self._conn.execute(
                    "SELECT local_track_row_id FROM reviewed_track_group_members WHERE group_id=? ORDER BY local_track_row_id",
                    (row["group_id"],),
                ).fetchall()
                groups.append(
                    TrackGroup(
                        group_id=row["group_id"],
                        incident_id=row["incident_id"],
                        label=row["label"],
                        note=row["note"],
                        member_row_ids=[int(item[0]) for item in members],
                        created_at=row["created_at"],
                        operator_name=row["operator_name"],
                    )
                )
        return groups

    def add_review_op(self, incident_id: str, op_type: str, payload: dict[str, Any], operator_name: str) -> int:
        with self._lock:
            cursor = self._conn.execute(
                """
                INSERT INTO review_ops(incident_id, op_type, payload_json, undone, created_at, operator_name)
                VALUES (?,?,?,0,?,?)
                """,
                (incident_id, op_type, _dumps(payload), now_iso(), operator_name),
            )
            return int(cursor.lastrowid)

    def latest_open_review_op(self, incident_id: str) -> Optional[dict[str, Any]]:
        with self._lock:
            row = self._conn.execute(
                """
                SELECT * FROM review_ops
                WHERE incident_id=? AND undone=0
                ORDER BY op_id DESC LIMIT 1
                """,
                (incident_id,),
            ).fetchone()
        if row is None:
            return None
        data = dict(row)
        data["payload"] = _loads(data.pop("payload_json"), {})
        return data

    def mark_review_op_undone(self, op_id: int) -> None:
        with self._lock:
            self._conn.execute("UPDATE review_ops SET undone=1 WHERE op_id=?", (op_id,))

    def insert_observation(self, item: Observation) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO observations(
                    observation_id, incident_id, source_id, observation_type, start_ms, end_ms,
                    start_frame, end_frame, track_refs_json, description, review_status,
                    quality_json, limitations_json, analysis_run_id
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    item.observation_id,
                    item.incident_id,
                    item.source_id,
                    item.observation_type,
                    item.start_ms,
                    item.end_ms,
                    item.start_frame,
                    item.end_frame,
                    _dumps(item.local_track_ids),
                    item.description,
                    item.review_status,
                    _dumps(item.quality),
                    _dumps(item.limitations),
                    item.analysis_run_id,
                ),
            )

    def update_observation_status(self, observation_id: str, review_status: str) -> None:
        with self._lock:
            self._conn.execute(
                "UPDATE observations SET review_status=? WHERE observation_id=?",
                (review_status, observation_id),
            )

    def list_observations(self, incident_id: str) -> list[Observation]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM observations WHERE incident_id=? ORDER BY start_ms",
                (incident_id,),
            ).fetchall()
        return [self._observation(row) for row in rows]

    def delete_unreviewed_source_results(self, incident_id: str, source_id: str) -> None:
        kept = ("CONFIRMED", "REJECTED")
        with self._lock:
            self._conn.execute(
                """
                DELETE FROM observations
                WHERE incident_id=? AND source_id=? AND review_status NOT IN (?, ?)
                """,
                (incident_id, source_id, *kept),
            )
            rows = self._conn.execute(
                "SELECT event_id, source_ids_json, review_status FROM incident_events WHERE incident_id=?",
                (incident_id,),
            ).fetchall()
            for row in rows:
                if row["review_status"] in kept:
                    continue
                sources = _loads(row["source_ids_json"], [])
                if sources == [source_id]:
                    self._conn.execute("DELETE FROM incident_events WHERE event_id=?", (row["event_id"],))

    def _observation(self, row: sqlite3.Row) -> Observation:
        return Observation(
            observation_id=row["observation_id"],
            incident_id=row["incident_id"],
            source_id=row["source_id"],
            observation_type=row["observation_type"],
            start_ms=int(row["start_ms"]),
            end_ms=int(row["end_ms"]),
            start_frame=int(row["start_frame"]),
            end_frame=int(row["end_frame"]),
            local_track_ids=_loads(row["track_refs_json"], []),
            description=row["description"],
            review_status=row["review_status"],
            quality=_loads(row["quality_json"], {}),
            limitations=_loads(row["limitations_json"], []),
            analysis_run_id=row["analysis_run_id"],
        )

    def insert_event(self, item: IncidentEvent) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO incident_events(
                    event_id, incident_id, event_type, start_ms, end_ms, source_ids_json,
                    related_track_ids_json, description, review_status, evidence_refs_json,
                    limitations_json, relations_json, analysis_run_id, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    item.event_id,
                    item.incident_id,
                    item.event_type,
                    item.start_ms,
                    item.end_ms,
                    _dumps(item.source_ids),
                    _dumps(item.related_track_ids),
                    item.description,
                    item.review_status,
                    _dumps(item.evidence_refs),
                    _dumps(item.limitations),
                    _dumps(item.relations),
                    item.analysis_run_id,
                    item.created_at,
                    item.updated_at,
                ),
            )

    def list_events(self, incident_id: str) -> list[IncidentEvent]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM incident_events WHERE incident_id=? ORDER BY start_ms, event_id",
                (incident_id,),
            ).fetchall()
        return [self._event(row) for row in rows]

    def get_event(self, event_id: str) -> Optional[IncidentEvent]:
        with self._lock:
            row = self._conn.execute("SELECT * FROM incident_events WHERE event_id=?", (event_id,)).fetchone()
        return None if row is None else self._event(row)

    def update_event(self, event_id: str, **fields: Any) -> None:
        allowed = {"review_status", "description", "relations_json", "evidence_refs_json", "limitations_json"}
        sets = ["updated_at=?"]
        values: list[Any] = [now_iso()]
        for key, value in fields.items():
            if key not in allowed:
                raise KeyError(key)
            sets.append(f"{key}=?")
            values.append(value)
        values.append(event_id)
        with self._lock:
            self._conn.execute(f"UPDATE incident_events SET {', '.join(sets)} WHERE event_id=?", values)

    def _event(self, row: sqlite3.Row) -> IncidentEvent:
        return IncidentEvent(
            event_id=row["event_id"],
            incident_id=row["incident_id"],
            event_type=row["event_type"],
            start_ms=int(row["start_ms"]),
            end_ms=int(row["end_ms"]),
            source_ids=_loads(row["source_ids_json"], []),
            related_track_ids=_loads(row["related_track_ids_json"], []),
            description=row["description"],
            review_status=row["review_status"],
            evidence_refs=_loads(row["evidence_refs_json"], []),
            limitations=_loads(row["limitations_json"], []),
            relations=_loads(row["relations_json"], []),
            analysis_run_id=row["analysis_run_id"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def insert_evidence(self, item: EvidenceItem) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO evidence_items(
                    evidence_id, incident_id, event_id, kind, file_path, source_id, frame_index,
                    source_time_ms, timeline_ms, sha256, note, created_at, operator_name
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    item.evidence_id,
                    item.incident_id,
                    item.event_id,
                    item.kind,
                    item.file_path,
                    item.source_id,
                    item.frame_index,
                    item.source_time_ms,
                    item.timeline_ms,
                    item.sha256,
                    item.note,
                    item.created_at,
                    item.operator_name,
                ),
            )

    def list_evidence(self, incident_id: str) -> list[EvidenceItem]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM evidence_items WHERE incident_id=? ORDER BY created_at",
                (incident_id,),
            ).fetchall()
        return [
            EvidenceItem(
                evidence_id=row["evidence_id"],
                incident_id=row["incident_id"],
                event_id=row["event_id"],
                kind=row["kind"],
                file_path=row["file_path"],
                source_id=row["source_id"],
                frame_index=row["frame_index"],
                source_time_ms=row["source_time_ms"],
                timeline_ms=row["timeline_ms"],
                sha256=row["sha256"],
                note=row["note"],
                created_at=row["created_at"],
                operator_name=row["operator_name"],
            )
            for row in rows
        ]

    def add_annotation(
        self,
        incident_id: str,
        body: str,
        operator_name: str,
        event_id: str | None = None,
        action_label: str | None = None,
    ) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO operator_annotations(incident_id, event_id, body, action_label, operator_name, created_at)
                VALUES (?,?,?,?,?,?)
                """,
                (incident_id, event_id, body, action_label, operator_name, now_iso()),
            )

    def list_annotations(self, incident_id: str, event_id: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            if event_id is None:
                rows = self._conn.execute(
                    "SELECT * FROM operator_annotations WHERE incident_id=? ORDER BY annotation_id",
                    (incident_id,),
                ).fetchall()
            else:
                rows = self._conn.execute(
                    """
                    SELECT * FROM operator_annotations
                    WHERE incident_id=? AND event_id=?
                    ORDER BY annotation_id
                    """,
                    (incident_id, event_id),
                ).fetchall()
        return [dict(row) for row in rows]

    def insert_run(self, item: AnalysisRun) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO analysis_runs(
                    run_id, incident_id, status, started_at, finished_at, model_id, tracker_name,
                    device, stride, frames_processed, frames_total, error, config_json
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    item.run_id,
                    item.incident_id,
                    item.status,
                    item.started_at,
                    item.finished_at,
                    item.model_id,
                    item.tracker_name,
                    item.device,
                    item.stride,
                    item.frames_processed,
                    item.frames_total,
                    item.error,
                    _dumps(item.config),
                ),
            )

    def update_run(self, run_id: str, **fields: Any) -> None:
        allowed = {"status", "finished_at", "frames_processed", "frames_total", "error", "model_id"}
        sets = []
        values: list[Any] = []
        for key, value in fields.items():
            if key not in allowed:
                raise KeyError(key)
            sets.append(f"{key}=?")
            values.append(value)
        values.append(run_id)
        with self._lock:
            self._conn.execute(f"UPDATE analysis_runs SET {', '.join(sets)} WHERE run_id=?", values)

    def list_runs(self, incident_id: str) -> list[AnalysisRun]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM analysis_runs WHERE incident_id=? ORDER BY started_at",
                (incident_id,),
            ).fetchall()
        return [
            AnalysisRun(
                run_id=row["run_id"],
                incident_id=row["incident_id"],
                status=row["status"],
                started_at=row["started_at"],
                finished_at=row["finished_at"],
                model_id=row["model_id"],
                tracker_name=row["tracker_name"],
                device=row["device"],
                stride=int(row["stride"]),
                frames_processed=int(row["frames_processed"]),
                frames_total=int(row["frames_total"]),
                error=row["error"],
                config=_loads(row["config_json"], {}),
            )
            for row in rows
        ]

    def replace_frame_tracks(self, incident_id: str, source_id: str, rows: list[tuple]) -> None:
        with self._lock:
            self._conn.execute(
                "DELETE FROM frame_tracks WHERE incident_id=? AND source_id=?",
                (incident_id, source_id),
            )
            self._conn.executemany(
                """
                INSERT INTO frame_tracks(
                    incident_id, source_id, frame_index, time_ms, local_track_id, person_label,
                    x1, y1, x2, y2, keypoints_json
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
                """,
                rows,
            )

    def frame_tracks_at(self, source_id: str, frame_index: int) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT * FROM frame_tracks
                WHERE source_id=? AND frame_index=?
                ORDER BY local_track_id
                """,
                (source_id, frame_index),
            ).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["keypoints"] = _loads(item.pop("keypoints_json"), None)
            result.append(item)
        return result

    def replace_pts(self, source_id: str, rows: list[tuple[int, int]]) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM pts_index WHERE source_id=?", (source_id,))
            self._conn.executemany(
                "INSERT INTO pts_index(source_id, frame_index, time_ms) VALUES (?,?,?)",
                [(source_id, frame_index, time_ms) for frame_index, time_ms in rows],
            )

    def time_for_frame(self, source_id: str, frame_index: int) -> Optional[int]:
        with self._lock:
            row = self._conn.execute(
                "SELECT time_ms FROM pts_index WHERE source_id=? AND frame_index=?",
                (source_id, frame_index),
            ).fetchone()
        if row is None:
            return None
        return int(row[0])

    def nearest_frame(self, source_id: str, time_ms: int) -> Optional[tuple[int, int]]:
        with self._lock:
            row = self._conn.execute(
                """
                SELECT frame_index, time_ms FROM pts_index
                WHERE source_id=? AND time_ms>=?
                ORDER BY time_ms LIMIT 1
                """,
                (source_id, time_ms),
            ).fetchone()
            if row is None:
                row = self._conn.execute(
                    "SELECT frame_index, time_ms FROM pts_index WHERE source_id=? ORDER BY time_ms DESC LIMIT 1",
                    (source_id,),
                ).fetchone()
        if row is None:
            return None
        return int(row[0]), int(row[1])

    def delete_incident_records(self, incident_id: str) -> None:
        with self._lock:
            self._conn.execute(
                "DELETE FROM pts_index WHERE source_id IN (SELECT source_id FROM video_sources WHERE incident_id=?)",
                (incident_id,),
            )
            self._conn.execute("DELETE FROM frame_tracks WHERE incident_id=?", (incident_id,))
            self._conn.execute("DELETE FROM review_ops WHERE incident_id=?", (incident_id,))
            self._conn.execute("DELETE FROM incidents WHERE incident_id=?", (incident_id,))
