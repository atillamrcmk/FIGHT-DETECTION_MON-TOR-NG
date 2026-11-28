from __future__ import annotations

import math
import threading
from typing import Any, Callable, Iterator

from app.incident_analysis.analysis.temporal.engine import analyze_tracks
from app.incident_analysis.analysis.temporal.relations import relate_events
from app.incident_analysis.analysis.types import TrackSample
from app.incident_analysis.application.text_guard import reject_role_language
from app.incident_analysis.configuration.settings import IncidentSettings
from app.incident_analysis.domain.entities import AnalysisRun, IncidentEvent, LocalTrack, Observation, VideoSource
from app.incident_analysis.domain.enums import OBSERVATION_TEXT_TR, ReviewStatus, RunStatus, VideoHealth
from app.incident_analysis.domain.errors import IncidentError
from app.incident_analysis.infrastructure.clock import now_iso
from app.incident_analysis.infrastructure.storage.repository import IncidentRepository, _dumps
from app.incident_analysis.infrastructure.tracking.adapters import create_tracker
from app.incident_analysis.infrastructure.video.cursor import CvVideoCursor, FrameView, measure_frame
from app.incident_analysis.infrastructure.video.probe import sha256_file
from pathlib import Path


class AnalysisJobService:
    def __init__(self, repo: IncidentRepository, settings: IncidentSettings, operator: str) -> None:
        self.repo = repo
        self.settings = settings
        self.operator = operator
        self._cancel = threading.Event()
        self._thread: threading.Thread | None = None
        self.state: dict[str, Any] = {
            "status": "idle",
            "frames_done": 0,
            "frames_total": 0,
            "eta_s": None,
            "message": "",
            "error": "",
            "run_id": "",
        }

    def request_cancel(self) -> None:
        self._cancel.set()
        self.state["message"] = "İptal istendi."

    def start(
        self,
        incident_id: str,
        *,
        device: str = "cpu",
        stride: int = 1,
        provider: Any = None,
        cursors: dict[str, Iterator[FrameView]] | None = None,
    ) -> None:
        if self._thread and self._thread.is_alive():
            raise IncidentError("Analiz zaten çalışıyor.")
        self._cancel.clear()
        self._thread = threading.Thread(
            target=self.run_blocking,
            kwargs={
                "incident_id": incident_id,
                "device": device,
                "stride": stride,
                "provider": provider,
                "cursors": cursors,
            },
            daemon=True,
        )
        self._thread.start()

    def run_blocking(
        self,
        incident_id: str,
        *,
        device: str = "cpu",
        stride: int = 1,
        provider: Any = None,
        cursors: dict[str, Iterator[FrameView]] | None = None,
    ) -> str:
        sources = [source for source in self.repo.list_sources(incident_id)]
        usable = [source for source in sources if source.health not in {VideoHealth.CORRUPT.value, VideoHealth.UNSUPPORTED.value, VideoHealth.MISSING.value}]
        total = 0
        for source in usable:
            if source.frame_count > 0:
                total += max(1, math.ceil(source.frame_count / max(1, stride)))
        run_id = self.repo.allocate_run_id(incident_id)
        started = now_iso()
        self.repo.insert_run(
            AnalysisRun(
                run_id=run_id,
                incident_id=incident_id,
                status=RunStatus.RUNNING.value,
                started_at=started,
                finished_at=None,
                model_id="",
                tracker_name=self.settings.tracker_name,
                device=device,
                stride=max(1, int(stride)),
                frames_processed=0,
                frames_total=total,
                error="",
                config={"stride": stride, "tracker": self.settings.tracker_name},
            )
        )
        self.state.update({"status": "running", "frames_done": 0, "frames_total": total, "eta_s": None, "error": "", "run_id": run_id, "message": "Analiz başladı."})
        errors: list[str] = []
        processed_any = False
        model_id = ""
        begun = _now_seconds()
        done = 0
        try:
            for source in sources:
                if self._cancel.is_set():
                    break
                if source.health in {VideoHealth.CORRUPT.value, VideoHealth.UNSUPPORTED.value, VideoHealth.MISSING.value}:
                    errors.append(f"{source.camera_id}: {source.health_detail or source.health}")
                    continue
                if source.stale_reason:
                    errors.append(f"{source.camera_id}: {source.stale_reason} Analiz bu kaynak için başlatılmadı.")
                    continue
                try:
                    count, model_id = self._process_source(
                        source,
                        run_id=run_id,
                        device=device,
                        stride=max(1, int(stride)),
                        provider=provider,
                        cursor=None if cursors is None else cursors.get(source.source_id),
                        on_frame=lambda: self._tick(done_box := None),
                    )
                except _Cancelled:
                    processed_any = True
                    break
                except Exception as exc:
                    errors.append(f"{source.camera_id}: {exc}")
                    continue
                done += count
                processed_any = processed_any or count >= 0
                self._publish(done, total, begun, f"{source.camera_id} tamamlandı.")
            self._relate(incident_id)
        finally:
            status = self._final_status(errors, processed_any)
            message = "\n".join(errors)
            if self._cancel.is_set():
                message = (message + "\n" if message else "") + "Analiz iptal edildi. İşlenmeyen bölüm için gözlem üretilmedi."
            self.repo.update_run(
                run_id,
                status=status,
                finished_at=now_iso(),
                frames_processed=self.state["frames_done"],
                frames_total=total,
                error=message,
                model_id=model_id,
            )
            if model_id:
                import json

                self.repo.update_incident_fields(incident_id, model_versions_json=json.dumps({"pose": model_id}, ensure_ascii=False))
            self.repo.audit(self.operator, "analysis.finish", {"run_id": run_id, "status": status}, incident_id)
            self.state["status"] = status
            self.state["error"] = message
            self.state["message"] = status
        return status

    def _tick(self, _unused: Any) -> None:
        return None

    def _publish(self, done: int, total: int, begun: float, message: str) -> None:
        elapsed = max(0.001, _now_seconds() - begun)
        eta = None
        if done > 0 and total > done:
            eta = int((total - done) * (elapsed / done))
        self.state.update({"frames_done": done, "frames_total": total, "eta_s": eta, "message": message})

    def _final_status(self, errors: list[str], processed_any: bool) -> str:
        if self._cancel.is_set():
            return RunStatus.CANCELLED.value
        if errors and processed_any:
            return RunStatus.PARTIAL.value
        if errors and not processed_any:
            return RunStatus.FAILED.value
        return RunStatus.COMPLETED.value

    def _process_source(
        self,
        source: VideoSource,
        *,
        run_id: str,
        device: str,
        stride: int,
        provider: Any,
        cursor: Iterator[FrameView] | None,
        on_frame: Callable[[], None],
    ) -> tuple[int, str]:
        path = Path(source.file_path)
        if path.is_file() and source.sha256 and sha256_file(path) != source.sha256:
            raise IncidentError("Kaynak dosyanın bütünlük özeti değişmiş. Analiz durduruldu.")
        if cursor is None:
            if provider is None:
                from app.incident_analysis.infrastructure.pose_provider import YoloPoseProvider, resolve_device

                provider = YoloPoseProvider(
                    self.settings.model_path,
                    device=resolve_device(device),
                    conf=self.settings.conf,
                    iou=self.settings.iou,
                    imgsz=self.settings.imgsz,
                )
            cursor = CvVideoCursor(path, stride=stride, nominal_fps=source.fps or 25.0)
        elif provider is None:
            provider = _EmptyPose()
        tracker = create_tracker(self.settings.tracker_name, min_hits=2)
        tracker.reset()
        labels: dict[int, str] = {track.local_track_id: track.person_label for track in self.repo.list_tracks(source.incident_id, source.source_id)}
        next_number = 0
        for label in labels.values():
            if label.startswith("P-"):
                try:
                    next_number = max(next_number, int(label[2:]))
                except ValueError:
                    pass
        existing_numbers = [
            track.person_label
            for track in self.repo.list_tracks(source.incident_id)
            if track.person_label.startswith("P-")
        ]
        for label in existing_numbers:
            try:
                next_number = max(next_number, int(label[2:]))
            except ValueError:
                pass
        samples: list[TrackSample] = []
        frame_rows: list[tuple] = []
        pts_rows: list[tuple[int, int]] = []
        previous_pose: dict[int, tuple[Any, Any]] = {}
        previous_small = None
        seen_basis = "pts"
        gaps: list[str] = []
        previous_time: int | None = None
        previous_index: int | None = None
        count = 0
        model_id = getattr(provider, "model_id", "provider")
        expected_step = int(round(1000.0 / source.fps * stride)) if source.fps else 0
        loop_error: Exception | None = None
        try:
            for view in cursor:
                if self._cancel.is_set():
                    break
                brightness, blur, scene, previous_small = measure_frame(view.frame, previous_small)
                if view.time_basis != "pts":
                    seen_basis = view.time_basis
                if (
                    previous_time is not None
                    and previous_index is not None
                    and view.frame_index - previous_index <= stride
                    and expected_step
                    and view.time_ms - previous_time > max(self.settings.params.gap_floor_ms, int(2.5 * expected_step))
                ):
                    gaps.append(f"{previous_time}-{view.time_ms} ms")
                previous_time = view.time_ms
                previous_index = view.frame_index
                pts_rows.append((view.frame_index, view.time_ms))
                detections = provider.detect(view.frame)
                active = tracker.update(detections)
                for track in active:
                    if track.local_track_id not in labels:
                        next_number += 1
                        labels[track.local_track_id] = f"P-{next_number:03d}"
                    pose = _pairs(track.keypoints_xy, track.keypoints_conf)
                    quality, visible = _pose_stats(pose)
                    wrist_px = _limb_disp(previous_pose.get(track.local_track_id), pose, (9, 10))
                    ankle_px = _limb_disp(previous_pose.get(track.local_track_id), pose, (15, 16))
                    previous_pose[track.local_track_id] = pose if pose is not None else previous_pose.get(track.local_track_id)
                    height = max(1.0, track.xyxy[3] - track.xyxy[1])
                    step_s = None
                    if samples:
                        same = [item for item in samples if item.local_track_id == track.local_track_id]
                        if same:
                            dt = (view.time_ms - same[-1].time_ms) / 1000.0
                            step_s = dt if dt > 0 else None
                    wrist_rate = None if wrist_px is None or not step_s else (wrist_px / height) / step_s
                    ankle_rate = None if ankle_px is None or not step_s else (ankle_px / height) / step_s
                    x1, y1, x2, y2 = track.xyxy
                    sample = TrackSample(
                        local_track_id=track.local_track_id,
                        frame_index=view.frame_index,
                        time_ms=view.time_ms,
                        x1=x1,
                        y1=y1,
                        x2=x2,
                        y2=y2,
                        pose_quality=quality,
                        visible_keypoints=visible,
                        wrist_speed_px=wrist_px,
                        ankle_speed_px=ankle_px,
                        brightness=brightness,
                        blur_score=blur,
                        scene_diff=scene,
                        near_border=_near_border(track.xyxy, source.width, source.height),
                        wrist_body_per_s=wrist_rate,
                        ankle_body_per_s=ankle_rate,
                    )
                    samples.append(sample)
                    frame_rows.append(
                        (
                            source.incident_id,
                            source.source_id,
                            view.frame_index,
                            view.time_ms,
                            track.local_track_id,
                            labels[track.local_track_id],
                            x1,
                            y1,
                            x2,
                            y2,
                            _dumps(_keypoints_payload(pose)),
                        )
                    )
                count += 1
                self.state["frames_done"] = self.state.get("frames_done", 0) + 1
                if count % 15 == 0:
                    self.state["message"] = f"{source.camera_id}: {count} kare"
                    on_frame()
        except Exception as exc:
            loop_error = exc
        if count > 0 or loop_error is None:
            self._persist_source(source, samples, labels, frame_rows, pts_rows, gaps, seen_basis, run_id)
        if loop_error is not None:
            raise loop_error
        if self._cancel.is_set():
            raise _Cancelled()
        return count, str(model_id)

    def _persist_source(
        self,
        source: VideoSource,
        samples: list[TrackSample],
        labels: dict[int, str],
        frame_rows: list[tuple],
        pts_rows: list[tuple[int, int]],
        gaps: list[str],
        time_basis: str,
        run_id: str,
    ) -> None:
        by_track: dict[int, list[TrackSample]] = {}
        for sample in samples:
            by_track.setdefault(sample.local_track_id, []).append(sample)
        with self.repo.transaction():
            for track_id, points in by_track.items():
                points.sort(key=lambda item: item.time_ms)
                ambiguous = _track_ambiguous(points)
                self.repo.upsert_track(
                    LocalTrack(
                        row_id=0,
                        incident_id=source.incident_id,
                        source_id=source.source_id,
                        local_track_id=track_id,
                        person_label=labels[track_id],
                        first_frame=points[0].frame_index,
                        last_frame=points[-1].frame_index,
                        first_time_ms=points[0].time_ms,
                        last_time_ms=points[-1].time_ms,
                        quality={"samples": len(points), "ambiguous": ambiguous},
                        ambiguity=ambiguous,
                    )
                )
            self.repo.replace_frame_tracks(source.incident_id, source.source_id, frame_rows)
            self.repo.replace_pts(source.source_id, pts_rows)
            detail = source.health_detail or ""
            if gaps:
                detail = (detail + " " if detail else "") + "Kayıt kesintisi: " + ", ".join(gaps[:8])
            if time_basis != "pts":
                detail = (detail + " " if detail else "") + "Bazı karelerde PTS okunamadı; nominal FPS kullanıldı."
            fields: dict[str, Any] = {"time_basis": time_basis}
            if detail != (source.health_detail or ""):
                fields["health_detail"] = detail.strip()
                if gaps and source.health == VideoHealth.OK.value:
                    fields["health"] = VideoHealth.INTERRUPTED.value
            self.repo.update_source(source.source_id, **fields)
            sync_quality = "operator_confirmed" if source.sync_state == "CONFIRMED" else "not_synchronized"
            drafts = analyze_tracks(samples, frame_h=source.height or 1, params=self.settings.params, sync_quality=sync_quality)
            protected = [
                event
                for event in self.repo.list_events(source.incident_id)
                if event.review_status in {ReviewStatus.CONFIRMED.value, ReviewStatus.REJECTED.value}
                and event.source_ids == [source.source_id]
            ]
            self.repo.delete_unreviewed_source_results(source.incident_id, source.source_id)
            for draft in drafts:
                if _blocked(draft, protected):
                    continue
                description = reject_role_language(_describe(draft, labels))
                observation_id = self.repo.allocate_observation_id(source.incident_id)
                self.repo.insert_observation(
                    Observation(
                        observation_id=observation_id,
                        incident_id=source.incident_id,
                        source_id=source.source_id,
                        observation_type=draft.observation_type,
                        start_ms=draft.start_ms,
                        end_ms=draft.end_ms,
                        start_frame=draft.start_frame,
                        end_frame=draft.end_frame,
                        local_track_ids=list(draft.local_track_ids),
                        description=description,
                        review_status=draft.review_status,
                        quality=draft.quality,
                        limitations=list(draft.limitations),
                        analysis_run_id=run_id,
                    )
                )
                event_id = self.repo.allocate_event_id(source.incident_id)
                now = now_iso()
                self.repo.insert_event(
                    IncidentEvent(
                        event_id=event_id,
                        incident_id=source.incident_id,
                        event_type=draft.observation_type,
                        start_ms=draft.start_ms,
                        end_ms=draft.end_ms,
                        source_ids=[source.source_id],
                        related_track_ids=[f"TRACK-{track_id}" for track_id in draft.local_track_ids],
                        description=description,
                        review_status=draft.review_status,
                        evidence_refs=[],
                        limitations=list(draft.limitations),
                        relations=[],
                        analysis_run_id=run_id,
                        created_at=now,
                        updated_at=now,
                    )
                )
        from app.incident_analysis.application.services.sync_service import VideoSynchronizationService

        VideoSynchronizationService(self.repo, self.operator).record_drift(source.source_id, pts_rows, source.fps)

    def _relate(self, incident_id: str) -> None:
        events = self.repo.list_events(incident_id)
        for event in events:
            event.relations = []
        confirmed = {
            source.source_id
            for source in self.repo.list_sources(incident_id)
            if source.sync_state == "CONFIRMED" and source.offset_ms is not None
        }
        groups = []
        for group in self.repo.list_groups(incident_id):
            keys = set()
            for row_id in group.member_row_ids:
                track = self.repo.get_track(row_id)
                if track is not None:
                    keys.add((track.source_id, track.local_track_id))
            groups.append(keys)
        relate_events(events, confirmed, groups)
        for event in events:
            self.repo.update_event(event.event_id, relations_json=_dumps(event.relations))


class _Cancelled(Exception):
    pass


class _EmptyPose:
    model_id = "empty"

    def detect(self, _frame: Any) -> list[Any]:
        return []


def _now_seconds() -> float:
    import time

    return time.perf_counter()


def _pairs(keypoints_xy: Any, keypoints_conf: Any):
    if keypoints_xy is None or keypoints_conf is None:
        return None
    xy = keypoints_xy.tolist() if hasattr(keypoints_xy, "tolist") else keypoints_xy
    cf = keypoints_conf.tolist() if hasattr(keypoints_conf, "tolist") else keypoints_conf
    if not xy or not cf:
        return None
    return xy, cf


def _pose_stats(pose) -> tuple[float, int]:
    if pose is None:
        return 0.0, 0
    _xy, conf = pose
    if not conf:
        return 0.0, 0
    values = [float(item) for item in conf]
    visible = sum(1 for item in values if item >= 0.25)
    return sum(values) / len(values), visible


def _limb_disp(previous, current, indices: tuple[int, int]) -> float | None:
    if previous is None or current is None:
        return None
    prev_xy, prev_cf = previous
    xy, conf = current
    best = None
    for index in indices:
        if index >= len(conf) or index >= len(prev_cf):
            continue
        if float(conf[index]) < 0.25 or float(prev_cf[index]) < 0.25:
            continue
        dist = math.hypot(float(xy[index][0]) - float(prev_xy[index][0]), float(xy[index][1]) - float(prev_xy[index][1]))
        best = dist if best is None else max(best, dist)
    return best


def _near_border(xyxy: tuple[float, float, float, float], width: int, height: int, margin: float = 0.04) -> bool:
    if width <= 0 or height <= 0:
        return False
    x1, y1, x2, y2 = xyxy
    cx = (x1 + x2) / 2.0
    cy = (y1 + y2) / 2.0
    return cx <= margin * width or cy <= margin * height or cx >= (1.0 - margin) * width or cy >= (1.0 - margin) * height


def _keypoints_payload(pose) -> list | None:
    if pose is None:
        return None
    xy, conf = pose
    payload = []
    for index, point in enumerate(xy):
        score = float(conf[index]) if index < len(conf) else 0.0
        payload.append([round(float(point[0]), 1), round(float(point[1]), 1), round(score, 3)])
    return payload


def _describe(draft, labels: dict[int, str]) -> str:
    base = OBSERVATION_TEXT_TR.get(draft.observation_type, draft.observation_type)
    names = [labels.get(track_id, f"TRACK-{track_id}") for track_id in draft.local_track_ids]
    if names:
        return base + " İlgili geçici izler: " + ", ".join(names) + "."
    return base


def _blocked(draft, protected: list[IncidentEvent]) -> bool:
    refs = [f"TRACK-{track_id}" for track_id in draft.local_track_ids]
    for event in protected:
        if event.event_type != draft.observation_type:
            continue
        if list(event.related_track_ids) != refs:
            continue
        if draft.end_ms < event.start_ms or event.end_ms < draft.start_ms:
            continue
        return True
    return False


def _track_ambiguous(points: list[TrackSample]) -> bool:
    return any("kimlik belirsiz" in " ".join(getattr(point, "limitations", [])).casefold() for point in points)
