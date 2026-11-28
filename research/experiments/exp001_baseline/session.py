"""FIGHT hattını video başına sıfırlanmış durumda çağırır. Formülü kopyalayıp değiştirmez."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

from app.alerts.clip_recorder import ClipRecorder, ClipRecorderConfig
from app.analytics.aggression_analyzer import AggressionAnalyzer
from app.analytics.interaction_analyzer import InteractionAnalyzer
from app.analytics.movement_analyzer import MovementAnalyzer
from app.config import AppConfig
from app.incident_analysis.application.services.analysis_job import _pose_stats
from app.pipeline import Pipeline
from app.risk.fight_risk_engine import FightRiskEngine
from app.tracking.tracker import CentroidTracker


class HeadlessAlarmGate(ClipRecorder):
    """Canlı tetik zamanını kullanır. Klip baytı yazmaz."""

    def push_frame(self, frame_bgr: np.ndarray, fps: float) -> None:
        del frame_bgr
        self._last_fps = fps if fps and fps > 0 else self.cfg.fps_fallback
        if self._recording and time.time() >= self._record_until_t:
            self._recording = False
            self._frames_to_write = []

    def trigger(self, reason: str = "alarm") -> str | None:
        if not self.can_trigger():
            return None
        self._recording = True
        self._record_until_t = time.time() + float(self.cfg.post_seconds)
        self._cooldown_until_t = time.time() + float(self.cfg.cooldown_seconds)
        return reason


class FrameState:
    def __init__(self, app: AppConfig) -> None:
        self.tracker = CentroidTracker(app.tracking.max_distance_px, app.tracking.max_age_frames, app.tracking.min_hits)
        self.movement = MovementAnalyzer(app.features.movement_window)
        self.interaction = InteractionAnalyzer(app.features.interaction_distance_px, app.features.clustering_distance_px)
        self.engine = FightRiskEngine(
            {
                "movement": app.fight_weights.movement,
                "agitation": app.fight_weights.agitation,
                "interaction": app.fight_weights.interaction,
                "clustering": app.fight_weights.clustering,
                "scene_motion": app.fight_weights.scene_motion,
                "bonus_fast_close_and_agitated": app.fight_weights.bonus_fast_close_and_agitated,
                "fight_model": app.fight_weights.fight_model,
            },
            warning_thr=app.thresholds.warning,
            alarm_thr=app.thresholds.alarm,
        )
        self.gate = HeadlessAlarmGate(
            ClipRecorderConfig(
                clips_dir=".",
                pre_seconds=app.clip.pre_seconds,
                post_seconds=app.clip.post_seconds,
                cooldown_seconds=app.clip.cooldown_seconds,
                fps_fallback=app.clip.fps_fallback,
            )
        )
        self._prev_gray = None
        self.prev_centers: dict[int, tuple[float, float]] = {}
        self.prev_kpts: dict[int, tuple[Any, Any]] = {}
        self.aggression = AggressionAnalyzer(app.features.self_harm_head_radius_px)


def apply_direct_rules(
    app: AppConfig,
    tracks: list,
    level: str,
    risk_score: float,
    components: dict[str, float],
    interaction_score: float,
    clustering_score: float,
    agitation_score: float,
    movement_score: float,
    model_enabled: bool,
    model_score: float,
) -> tuple[str, float, dict[str, float], str | None]:
    """pipeline.py FIGHT doğrudan sinyal bloğu ile aynı koşullar."""
    components = dict(components)
    if len(tracks) < 2:
        return level, risk_score, components, None
    if model_enabled and model_score >= app.fight_direct_alarm_model_thr:
        components["direct_model_alarm"] = float(model_score)
        return "ALARM", max(float(risk_score), float(app.thresholds.alarm)), components, "direct_model_alarm"
    signals = 0
    if model_enabled and model_score >= app.fight_direct_warning_model_thr:
        signals += 1
    if float(interaction_score) >= float(app.fight_direct_warning_interaction_thr):
        signals += 1
    if float(agitation_score) >= float(app.fight_direct_warning_agitation_thr):
        signals += 1
    if float(movement_score) >= float(app.fight_direct_warning_movement_thr):
        signals += 1
    if float(clustering_score) >= float(app.fight_direct_warning_clustering_thr):
        signals += 1
    if level != "ALARM" and signals >= int(app.fight_direct_min_signals_alarm):
        components["direct_multi_signal_alarm"] = float(signals)
        return "ALARM", max(float(risk_score), float(app.thresholds.alarm)), components, "direct_multi_signal_alarm"
    if level == "NORMAL" and signals >= int(app.fight_direct_min_signals_warning):
        components["direct_multi_signal_warning"] = float(signals)
        return "UYARI", max(float(risk_score), float(app.thresholds.warning)), components, "direct_multi_signal_warning"
    return level, risk_score, components, None


def pose_quality(detections: list) -> float | None:
    values = []
    for detection in detections:
        if detection.keypoints_conf is None:
            continue
        quality, _visible = _pose_stats((detection.keypoints_xy, [float(item) for item in detection.keypoints_conf]))
        values.append(quality)
    if not values:
        return None
    return float(sum(values) / len(values))


def score_frame(app: AppConfig, state: FrameState, frame: np.ndarray, pose, model_enabled: bool, fps: float) -> dict:
    resized = Pipeline._resize_letterbox(None, frame, app.resize_to)
    detections = pose.detect(resized)
    tracks = state.tracker.update(Pipeline._detections_from_pose(None, detections))
    centers = {track.track_id: track.center for track in tracks}
    features = state.interaction.compute_tracked(centers, state.prev_centers)
    state.prev_centers = centers
    scene = Pipeline._scene_motion_score(state, resized)
    movement_scores = []
    agitation_scores = []
    for track in tracks:
        movement_scores.append(state.movement.compute(track.history_centers).movement_score)
        previous = state.prev_kpts.get(track.track_id)
        agitation = state.aggression.compute(
            track.keypoints_xy,
            track.keypoints_conf,
            previous[0] if previous else None,
            previous[1] if previous else None,
        )
        agitation_scores.append(agitation.pose_agitation_score)
        if track.keypoints_xy is not None and track.keypoints_conf is not None:
            state.prev_kpts[track.track_id] = (track.keypoints_xy.copy(), track.keypoints_conf.copy())
    movement_score = float(max(movement_scores) if movement_scores else 0.0)
    agitation_score = float(max(agitation_scores) if agitation_scores else 0.0)
    result = state.engine.compute(
        movement_score,
        agitation_score,
        features.interaction_score,
        features.clustering_score,
        scene,
        0.0,
        ((features.interaction_score > 35.0) and (agitation_score > 55.0))
        or ((movement_score > 70.0) and (agitation_score > 55.0)),
        features.active_interactions,
    )
    level, risk_score, components, reason = apply_direct_rules(
        app,
        tracks,
        result.level,
        result.risk_score,
        result.components,
        features.interaction_score,
        features.clustering_score,
        agitation_score,
        movement_score,
        model_enabled,
        0.0,
    )
    state.gate.push_frame(resized, fps=fps)
    triggered = state.gate.trigger(reason or result.main_reason) if level == "ALARM" else None
    if level == "ALARM" and triggered:
        alarm_state = "TRIGGERED"
    elif level == "ALARM":
        alarm_state = "BLOCKED"
    else:
        alarm_state = "IDLE"
    return {
        "risk_score": float(risk_score),
        "risk_level": level,
        "person_count": len(tracks),
        "detected_person_count": len(detections),
        "pose_quality": pose_quality(detections),
        "components": components,
        "alarm_state": alarm_state,
        "main_reason": reason or result.main_reason,
    }


def analyze_video(app: AppConfig, pose, path: Path, model_enabled: bool) -> tuple[list[dict], str]:
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        capture.release()
        return [], "FAILED"
    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
    if fps <= 1e-3 or fps != fps:
        fps = float(app.clip.fps_fallback)
    state = FrameState(app)
    rows = []
    index = 0
    failed = 0
    while True:
        started = time.perf_counter()
        ok, frame = capture.read()
        if not ok or frame is None:
            break
        error = ""
        try:
            scored = score_frame(app, state, frame, pose, model_enabled, fps)
        except Exception as exc:
            failed += 1
            error = str(exc)
            scored = {
                "risk_score": None,
                "risk_level": None,
                "person_count": None,
                "detected_person_count": None,
                "pose_quality": None,
                "components": {},
                "alarm_state": "ERROR",
                "main_reason": "",
            }
        elapsed = (time.perf_counter() - started) * 1000.0
        scored["frame_index"] = index
        scored["timestamp_ms"] = int(round(index * 1000.0 / fps)) if fps > 0 else None
        scored["frame_duration_ms"] = (1000.0 / fps) if fps > 0 else None
        scored["processing_time_ms"] = elapsed
        scored["error_status"] = error or None
        scored["fps"] = fps
        rows.append(scored)
        index += 1
    capture.release()
    if not rows or failed == len(rows):
        return rows, "FAILED"
    return rows, "COMPLETED"
