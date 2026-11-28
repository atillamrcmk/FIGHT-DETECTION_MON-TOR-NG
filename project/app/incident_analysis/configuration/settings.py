from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


def project_root() -> Path:
    return Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class AnalysisParams:
    """Heuristik eşikler. Kalibre edilmiş olasılık değildir."""

    gap_floor_ms: int = 400
    gap_factor: float = 2.5
    min_motion_ms: int = 400
    min_sudden_ms: int = 160
    min_fall_ms: int = 200
    merge_gap_ms: int = 250
    inactivity_seconds: float = 8.0
    stopped_body_per_s: float = 0.25
    running_body_per_s: float = 1.6
    direction_deg: float = 70.0
    limb_body_per_s: float = 3.0
    fall_drop_body: float = 0.65
    fall_aspect_delta: float = 0.30
    posture_aspect_delta: float = 0.40
    near_ground_y: float = 0.88
    near_ground_aspect: float = 1.20
    approach_body: float = 0.35
    contact_distance_body: float = 0.70
    contact_iou: float = 0.05
    cluster_body: float = 1.6
    cluster_min_people: int = 3
    low_brightness: float = 35.0
    insufficient_brightness: float = 18.0
    low_pose_quality: float = 0.35
    medium_pose_quality: float = 0.65
    min_visible_keypoints: int = 5
    low_bbox_height_px: float = 48.0
    blur_low: float = 20.0
    scene_motion_high: float = 0.35
    occlusion_iou: float = 0.45
    border_margin: float = 0.04


@dataclass(frozen=True)
class IncidentSettings:
    data_dir: Path
    model_path: Path
    analysis_version: str = "incident-analysis-1.0.0"
    tracker_name: str = "centroid"
    stride: int = 1
    conf: float = 0.25
    iou: float = 0.45
    imgsz: int = 640
    retention_days: int = 0
    params: AnalysisParams = AnalysisParams()

    @classmethod
    def load(cls) -> "IncidentSettings":
        root = project_root()
        return cls(
            data_dir=root / "data" / "incidents",
            model_path=root / "yolov8n-pose.pt",
        )

    @property
    def db_path(self) -> Path:
        return self.data_dir / "incidents.sqlite"
