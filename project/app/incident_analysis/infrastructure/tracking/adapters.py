from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.incident_analysis.domain.errors import TrackerUnavailable

SUPPORTED_TRACKERS = ("centroid",)
UNAVAILABLE_TRACKERS = {
    "bytetrack": "ByteTrack bu sürümde bağlı değil.",
    "botsort": "BoT-SORT bu sürümde bağlı değil.",
}


@dataclass
class AdaptedTrack:
    local_track_id: int
    xyxy: tuple[float, float, float, float]
    conf: float
    keypoints_xy: Any
    keypoints_conf: Any
    hits: int
    time_since_update: int


class CentroidTrackerAdapter:
    name = "centroid"

    def __init__(self, max_distance_px: float = 80.0, max_age_frames: int = 30, min_hits: int = 2) -> None:
        self._kwargs = {
            "max_distance_px": max_distance_px,
            "max_age_frames": max_age_frames,
            "min_hits": min_hits,
        }
        self._min_hits = int(min_hits)
        self._tracker = self._new()

    def _new(self):
        from app.tracking.tracker import CentroidTracker

        return CentroidTracker(**self._kwargs)

    def reset(self) -> None:
        self._tracker = self._new()

    def update(self, detections: list[Any]) -> list[AdaptedTrack]:
        import numpy as np

        payload = []
        for detection in detections:
            xyxy = tuple(float(value) for value in detection.xyxy)
            keypoints_xy = getattr(detection, "keypoints_xy", None)
            keypoints_conf = getattr(detection, "keypoints_conf", None)
            if keypoints_xy is not None and not isinstance(keypoints_xy, np.ndarray):
                keypoints_xy = np.asarray(keypoints_xy, dtype="float32")
            if keypoints_conf is not None and not isinstance(keypoints_conf, np.ndarray):
                keypoints_conf = np.asarray(keypoints_conf, dtype="float32")
            payload.append(
                {
                    "xyxy": xyxy,
                    "conf": float(getattr(detection, "conf", 0.0)),
                    "keypoints_xy": keypoints_xy,
                    "keypoints_conf": keypoints_conf,
                }
            )
        tracks = self._tracker.update(payload)
        active = []
        for track in tracks:
            if track.time_since_update != 0 or track.hits < self._min_hits:
                continue
            active.append(
                AdaptedTrack(
                    local_track_id=int(track.track_id),
                    xyxy=tuple(float(value) for value in track.xyxy),
                    conf=float(track.conf),
                    keypoints_xy=track.keypoints_xy,
                    keypoints_conf=track.keypoints_conf,
                    hits=int(track.hits),
                    time_since_update=int(track.time_since_update),
                )
            )
        return active


def create_tracker(name: str, **kwargs) -> CentroidTrackerAdapter:
    key = (name or "").strip().lower()
    if key in UNAVAILABLE_TRACKERS:
        raise TrackerUnavailable(UNAVAILABLE_TRACKERS[key] + " Çalışan takipçi centroid.")
    if key != "centroid":
        raise TrackerUnavailable(f"Bilinmeyen takipçi: {name}")
    return CentroidTrackerAdapter(**kwargs)
