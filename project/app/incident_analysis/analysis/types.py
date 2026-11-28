from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class TrackSample:
    local_track_id: int
    frame_index: int
    time_ms: int
    x1: float
    y1: float
    x2: float
    y2: float
    pose_quality: float
    visible_keypoints: int
    wrist_speed_px: float | None
    ankle_speed_px: float | None
    brightness: float
    blur_score: float | None
    scene_diff: float
    near_border: bool
    wrist_body_per_s: float | None = None
    ankle_body_per_s: float | None = None

    @property
    def cx(self) -> float:
        return (self.x1 + self.x2) / 2.0

    @property
    def cy(self) -> float:
        return (self.y1 + self.y2) / 2.0

    @property
    def w(self) -> float:
        return max(1.0, self.x2 - self.x1)

    @property
    def h(self) -> float:
        return max(1.0, self.y2 - self.y1)

    @property
    def aspect(self) -> float:
        return self.w / self.h


@dataclass
class ObservationDraft:
    observation_type: str
    start_ms: int
    end_ms: int
    start_frame: int
    end_frame: int
    local_track_ids: list[int]
    review_status: str
    limitations: list[str] = field(default_factory=list)
    quality: dict = field(default_factory=dict)
