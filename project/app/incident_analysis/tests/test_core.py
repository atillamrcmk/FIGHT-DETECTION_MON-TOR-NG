from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.config import AppConfig
from app.incident_analysis.analysis.temporal.engine import analyze_tracks
from app.incident_analysis.analysis.temporal.relations import relate_events
from app.incident_analysis.analysis.types import TrackSample
from app.incident_analysis.application.context import open_context
from app.incident_analysis.configuration.settings import IncidentSettings
from app.incident_analysis.domain.entities import IncidentEvent, VideoSource
from app.incident_analysis.domain.errors import IncidentError, TrackerUnavailable
from app.incident_analysis.infrastructure.clock import now_iso
from app.incident_analysis.infrastructure.synchronization.math import (
    drift_ms,
    frame_from_nominal_fps,
    visual_shift,
)
from app.incident_analysis.infrastructure.tracking.adapters import create_tracker
from app.incident_analysis.infrastructure.video.cursor import FrameView
from app.incident_analysis.infrastructure.video.probe import probe_video, sha256_file


def sample(track_id: int, time_ms: int, x: float, **kwargs) -> TrackSample:
    values = dict(
        local_track_id=track_id,
        frame_index=time_ms // 40,
        time_ms=time_ms,
        x1=x,
        y1=20.0,
        x2=x + 40.0,
        y2=120.0,
        pose_quality=0.9,
        visible_keypoints=12,
        wrist_speed_px=None,
        ankle_speed_px=None,
        brightness=140.0,
        blur_score=80.0,
        scene_diff=0.01,
        near_border=False,
    )
    values.update(kwargs)
    return TrackSample(**values)


def types_of(drafts, kind: str | None = None) -> list:
    found = drafts if kind is None else [item for item in drafts if item.observation_type == kind]
    return found


class TemporalTests(unittest.TestCase):
    def test_walking_and_running_are_intervals(self) -> None:
        walking = [sample(1, t, 10 + i * 16) for i, t in enumerate((0, 200, 400, 600))]
        running = [sample(1, t, i * 40) for i, t in enumerate((0, 200, 400, 600))]
        self.assertTrue(any(item.observation_type == "WALKING" for item in analyze_tracks(walking, frame_h=200)))
        self.assertTrue(any(item.observation_type == "RUNNING_LIKE" for item in analyze_tracks(running, frame_h=200)))

    def test_gap_does_not_invent_motion(self) -> None:
        points = [sample(1, t, 10) for t in (0, 100, 200, 2000, 2100)]
        drafts = analyze_tracks(points, frame_h=200)
        missing = types_of(drafts, "MISSING_OBSERVATION")
        self.assertTrue(missing)
        for item in drafts:
            if item.observation_type == "WALKING":
                self.assertLess(item.end_ms - item.start_ms, 1500)
                self.assertFalse(item.start_ms < 200 and item.end_ms > 2000)

    def test_proximity_without_limb_is_not_contact(self) -> None:
        close = []
        for time_ms in (0, 200, 400):
            close.append(sample(1, time_ms, 0, x2=50, y2=120))
            close.append(sample(2, time_ms, 20, x2=70, y2=120))
        drafts = analyze_tracks(close, frame_h=200)
        self.assertFalse(any(item.observation_type == "POSSIBLE_CONTACT" for item in drafts))

    def test_contact_needs_limb_motion(self) -> None:
        points = []
        for time_ms in (0, 200, 400):
            points.append(sample(1, time_ms, 0, x2=50, y2=120))
            points.append(sample(2, time_ms, 20, x2=70, y2=120, wrist_body_per_s=4.0))
        drafts = analyze_tracks(points, frame_h=200)
        self.assertTrue(any(item.observation_type == "POSSIBLE_CONTACT" for item in drafts))
        contact = next(item for item in drafts if item.observation_type == "POSSIBLE_CONTACT")
        self.assertIn(1, contact.local_track_ids)
        self.assertIn(2, contact.local_track_ids)
        self.assertTrue(any("temas" in note.casefold() for note in contact.limitations))

    def test_approach_can_exist_without_contact(self) -> None:
        points = []
        for index, time_ms in enumerate((0, 250, 500)):
            points.append(sample(1, time_ms, 0, x2=40, y2=120))
            points.append(sample(2, time_ms, 180 - index * 70, x2=220 - index * 70, y2=120))
        drafts = analyze_tracks(points, frame_h=200)
        self.assertTrue(any(item.observation_type == "APPROACH" for item in drafts))
        self.assertFalse(any(item.observation_type == "POSSIBLE_CONTACT" for item in drafts))

    def test_three_people_can_cluster(self) -> None:
        points = []
        for time_ms in (0, 200, 400):
            points.extend(sample(track_id, time_ms, track_id * 30, x2=track_id * 30 + 40, y2=120) for track_id in (1, 2, 3))
        drafts = analyze_tracks(points, frame_h=200)
        clusters = types_of(drafts, "CLUSTERING")
        self.assertTrue(clusters)
        self.assertGreaterEqual(len(clusters[0].local_track_ids), 3)

    def test_low_light_is_not_classified_as_walking(self) -> None:
        points = [sample(1, t, i * 20, pose_quality=0.05, visible_keypoints=1, brightness=5) for i, t in enumerate((0, 200, 400, 600))]
        drafts = analyze_tracks(points, frame_h=200)
        self.assertFalse(any(item.observation_type == "WALKING" for item in drafts))
        self.assertTrue(any(item.review_status == "INSUFFICIENT" for item in drafts))

    def test_camera_shift_suppresses_running(self) -> None:
        points = [sample(1, t, i * 50, scene_diff=0.8) for i, t in enumerate((0, 200, 400, 600))]
        drafts = analyze_tracks(points, frame_h=200)
        self.assertFalse(any(item.observation_type == "RUNNING_LIKE" for item in drafts))

    def test_no_role_language(self) -> None:
        points = [sample(1, t, i * 16) for i, t in enumerate((0, 200, 400, 600))]
        for item in analyze_tracks(points, frame_h=200):
            blob = item.observation_type + " ".join(item.limitations)
            for word in ("saldırgan", "mağdur", "suçlu"):
                self.assertNotIn(word, blob.casefold())


class RelationTests(unittest.TestCase):
    def test_conflict_keeps_both_events(self) -> None:
        left = _event("EVT-001", "POSSIBLE_CONTACT", "SRC-001")
        right = _event("EVT-002", "SEPARATION", "SRC-002")
        relate_events([left, right], {"SRC-001", "SRC-002"}, [])
        self.assertEqual(len(left.relations), 1)
        self.assertEqual(len(right.relations), 1)
        self.assertEqual(left.relations[0]["relation"], "camera_conflict_unlinked_identity")
        self.assertEqual(left.event_type, "POSSIBLE_CONTACT")
        self.assertEqual(right.event_type, "SEPARATION")

    def test_unconfirmed_sync_does_not_merge_clocks(self) -> None:
        left = _event("EVT-001", "WALKING", "SRC-001")
        right = _event("EVT-002", "WALKING", "SRC-002")
        relate_events([left, right], set(), [])
        self.assertEqual(left.relations, [])
        self.assertEqual(right.relations, [])


class StorageAndSyncTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.settings = IncidentSettings(data_dir=Path(self.tmp.name), model_path=Path(self.tmp.name) / "missing.pt")
        self.ctx = open_context("Ayşe", self.settings)

    def tearDown(self) -> None:
        self.ctx.close()
        self.tmp.cleanup()

    def test_create_archive_restart_and_rollback(self) -> None:
        incident = self.ctx.incidents.create(title="Koridor", event_date="2026-11-28", description="Kayıt incelemesi")
        self.assertTrue(incident.incident_id.startswith("INC-"))
        with self.assertRaises(RuntimeError):
            with self.ctx.repo.transaction():
                self.ctx.repo.audit("Ayşe", "should.rollback", {}, incident.incident_id)
                raise RuntimeError("dur")
        self.assertFalse(any(row["action"] == "should.rollback" for row in self.ctx.repo.list_audit(incident.incident_id)))
        again = open_context("Ayşe", self.settings)
        try:
            loaded = again.repo.get_incident(incident.incident_id)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded.title, "Koridor")
        finally:
            again.close()

    def test_labels_are_not_linked_across_incidents(self) -> None:
        first = self.ctx.incidents.create(title="Bir", event_date="2026-11-28")
        second = self.ctx.incidents.create(title="İki", event_date="2026-11-28")
        self._source(first.incident_id, "SRC-011")
        self._source(second.incident_id, "SRC-012")
        from app.incident_analysis.domain.entities import LocalTrack

        self.ctx.repo.upsert_track(LocalTrack(0, first.incident_id, "SRC-011", 1, "P-001", 0, 10, 0, 400, {}, False))
        self.ctx.repo.upsert_track(LocalTrack(0, second.incident_id, "SRC-012", 1, "P-001", 0, 10, 0, 400, {}, False))
        self.ctx.tracks.merge(
            first.incident_id,
            [self.ctx.repo.list_tracks(first.incident_id)[0].row_id, self._second_track(first.incident_id, "SRC-011")],
            note="aynı geçici etiket",
        )
        self.assertEqual(self.ctx.repo.list_groups(second.incident_id), [])
        self.ctx.tracks.undo(first.incident_id)
        self.assertEqual(self.ctx.repo.list_groups(first.incident_id), [])

    def test_sync_is_not_applied_until_confirmed(self) -> None:
        incident = self.ctx.incidents.create(title="Çok kamera", event_date="2026-11-28")
        left = self._source(incident.incident_id, "SRC-001", camera="CAM-01")
        right = self._source(incident.incident_id, "SRC-002", camera="CAM-02")
        self.ctx.sync.set_start_time(left.source_id, "2026-11-28T10:00:00+03:00")
        self.ctx.sync.set_start_time(right.source_id, "2026-11-28T10:00:02+03:00")
        proposal = self.ctx.sync.propose_from_metadata(incident.incident_id, right.source_id, left.source_id)
        self.assertEqual(proposal.state, "PROPOSED")
        stored = self.ctx.repo.get_source(right.source_id)
        self.assertIsNone(self.ctx.sync.effective_offset_ms(stored))
        state, shift, _corr, _note = visual_shift([0, 0, 0, 0, 0, 0, 0, 0], [0, 0, 0, 0, 0, 0, 0, 0], 100)
        self.assertEqual(state, "INSUFFICIENT")
        self.assertIsNone(shift)
        signal_a = [0, 0, 0, 5, 0, 0, 0, 0, 0, 0]
        signal_b = [0, 0, 0, 0, 0, 5, 0, 0, 0, 0]
        visual = self.ctx.sync.propose_from_visual(incident.incident_id, right.source_id, left.source_id, signal_a, signal_b, 100)
        self.assertEqual(visual.state, "PROPOSED")
        manual = self.ctx.sync.propose_manual_shift(incident.incident_id, right.source_id, left.source_id, 1500)
        self.assertEqual(manual.method, "manual_shift")
        self.assertEqual(manual.offset_ms, 1500)
        self.assertIsNone(self.ctx.sync.effective_offset_ms(self.ctx.repo.get_source(right.source_id)))
        self.ctx.sync.confirm(proposal.offset_id)
        confirmed = self.ctx.repo.get_source(right.source_id)
        self.assertEqual(confirmed.sync_state, "CONFIRMED")
        self.assertIsNotNone(self.ctx.sync.effective_offset_ms(confirmed))
        self.assertEqual(drift_ms([(0, 0), (25, 1000), (50, 2500)], 25), 500)
        self.ctx.sync.record_drift(right.source_id, [(0, 0), (25, 1000), (50, 4000)], 25)
        after = self.ctx.repo.get_source(right.source_id)
        self.assertEqual(after.offset_ms, confirmed.offset_ms)

    def test_review_report_and_rejected_phrase(self) -> None:
        incident = self.ctx.incidents.create(title="Rapor", event_date="2026-11-28", description="Türkçe açıklama: şğıüöç")
        event = _event("EVT-001", "WALKING", "SRC-001")
        event.incident_id = incident.incident_id
        event.description = "Yürüme ile uyumlu yer değiştirme gözlemlendi."
        self.ctx.repo.insert_event(event)
        report = self.ctx.reports.build(incident.incident_id)
        self.assertEqual(report["summary"], [])
        self.assertEqual(len(report["pending_observations"]), 1)
        with self.assertRaises(IncidentError):
            self.ctx.events.decide("EVT-001", "REJECTED", action_label="yumruk")
        self.ctx.events.decide("EVT-001", "CONFIRMED", note="Görüntü izlendi.", action_label="Operatör yumruk olarak not etti")
        report = self.ctx.reports.build(incident.incident_id)
        self.assertEqual(len(report["summary"]), 1)
        self.assertIn("şğıüöç", report["incident"]["description"])
        self.assertNotIn("yumruk", report["summary"][0].casefold())
        self.assertEqual(report["operator_annotations"][0]["action_label"], "Operatör yumruk olarak not etti")
        json_path = Path(self.tmp.name) / "rapor.json"
        pdf_path = Path(self.tmp.name) / "rapor.pdf"
        self.ctx.reports.write_json(incident.incident_id, json_path)
        self.ctx.reports.write_pdf(incident.incident_id, pdf_path)
        self.assertIn("Türkçe", json_path.read_text(encoding="utf-8"))
        self.assertTrue(pdf_path.read_bytes().startswith(b"%PDF"))

    def test_corrupt_video_is_not_modified(self) -> None:
        path = Path(self.tmp.name) / "bozuk.mp4"
        path.write_bytes(b"bu bir video degil")
        before = sha256_file(path)
        probed = probe_video(path)
        self.assertEqual(probed.health, "CORRUPT")
        self.assertEqual(sha256_file(path), before)

    def test_cancel_stops_job(self) -> None:
        incident = self.ctx.incidents.create(title="İptal", event_date="2026-11-28")
        self._source(incident.incident_id, "SRC-009", camera="CAM-09", frame_count=10)
        provider = _Provider()

        class _Cursor:
            def __iter__(self):
                for index in range(8):
                    if index == 3:
                        self_job.request_cancel()
                    yield FrameView(frame=object(), frame_index=index, time_ms=index * 100, time_basis="pts")

        self_job = self.ctx.jobs
        status = self.ctx.jobs.run_blocking(
            incident.incident_id,
            provider=provider,
            cursors={"SRC-009": _Cursor()},
        )
        self.assertEqual(status, "CANCELLED")
        self.assertLess(provider.calls, 8)
        self.assertIn("İşlenmeyen", self.ctx.repo.list_runs(incident.incident_id)[-1].error)

    def _source(self, incident_id: str, source_id: str, camera: str = "CAM-01", frame_count: int = 10) -> VideoSource:
        item = VideoSource(
            source_id=source_id,
            incident_id=incident_id,
            camera_id=camera,
            file_name="kayit.avi",
            file_path=str(Path(self.tmp.name) / "yok.avi"),
            container="avi",
            codec="MJPG",
            fps=25,
            fps_is_fallback=False,
            width=160,
            height=120,
            frame_count=frame_count,
            duration_ms=1000,
            start_time_iso=None,
            end_time_iso=None,
            health="OK",
            health_detail="",
            sha256="",
            integrity_checked_at=now_iso(),
            sync_state="UNKNOWN",
            offset_ms=None,
            time_basis="pts",
            stale_reason=None,
            created_at=now_iso(),
        )
        self.ctx.repo.insert_source(item)
        return item

    def _second_track(self, incident_id: str, source_id: str = "SRC-001") -> int:
        from app.incident_analysis.domain.entities import LocalTrack

        self.ctx.repo.upsert_track(LocalTrack(0, incident_id, source_id, 2, "P-002", 0, 10, 0, 400, {}, False))
        rows = self.ctx.repo.list_tracks(incident_id)
        return [row.row_id for row in rows if row.local_track_id == 2][0]


class TrackerAndClockTests(unittest.TestCase):
    def test_bytetrack_is_not_presented_as_ready(self) -> None:
        with self.assertRaises(TrackerUnavailable):
            create_tracker("bytetrack")
        with self.assertRaises(TrackerUnavailable):
            create_tracker("botsort")

    def test_centroid_keeps_id_for_small_motion(self) -> None:
        tracker = create_tracker("centroid", min_hits=1, max_distance_px=80)

        class Det:
            def __init__(self, xyxy):
                self.xyxy = xyxy
                self.conf = 0.9
                self.keypoints_xy = None
                self.keypoints_conf = None

        first = tracker.update([Det((0, 0, 40, 100))])
        second = tracker.update([Det((8, 2, 48, 102))])
        self.assertEqual(first[0].local_track_id, second[0].local_track_id)

    def test_nominal_fps_differs_by_source(self) -> None:
        self.assertEqual(frame_from_nominal_fps(1000, 10, 100), 10)
        self.assertEqual(frame_from_nominal_fps(1000, 25, 100), 25)

    def test_live_modes_remain(self) -> None:
        AppConfig(mode="FIGHT").validate()
        AppConfig(mode="MONITORING").validate()
        source = Path(ROOT, "app", "ui", "dashboard.py").read_text(encoding="utf-8")
        self.assertIn("Pipeline(cfg).run()", source)
        self.assertIn("Olay İnceleme", source)


class _Provider:
    def __init__(self) -> None:
        self.model_id = "test-provider"
        self.calls = 0

    def detect(self, _frame):
        self.calls += 1
        return []


def _event(event_id: str, event_type: str, source_id: str) -> IncidentEvent:
    return IncidentEvent(
        event_id=event_id,
        incident_id="INC-001",
        event_type=event_type,
        start_ms=1000,
        end_ms=2000,
        source_ids=[source_id],
        related_track_ids=["TRACK-1"],
        description="gözlem",
        review_status="PENDING",
        evidence_refs=[],
        limitations=[],
        relations=[],
        analysis_run_id="RUN-001",
        created_at="2026-11-28T00:00:00+03:00",
        updated_at="2026-11-28T00:00:00+03:00",
    )


if __name__ == "__main__":
    unittest.main()
