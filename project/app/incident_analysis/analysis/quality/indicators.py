from __future__ import annotations

from app.incident_analysis.analysis.types import TrackSample
from app.incident_analysis.configuration.settings import AnalysisParams


def pose_band(quality: float, params: AnalysisParams) -> str:
    if quality < params.low_pose_quality:
        return "low"
    if quality < params.medium_pose_quality:
        return "medium"
    return "high"


def worse_band(a: str, b: str) -> str:
    order = {"high": 0, "medium": 1, "low": 2, "unknown": 3, "not_applicable": 3}
    return a if order.get(a, 3) >= order.get(b, 3) else b


def sample_limitations(sample: TrackSample, frame_h: int, params: AnalysisParams) -> list[str]:
    notes: list[str] = []
    if sample.visible_keypoints < params.min_visible_keypoints or sample.pose_quality < params.low_pose_quality:
        notes.append("Eksik veya düşük güvenli pose noktaları.")
    if sample.h < params.low_bbox_height_px:
        notes.append("Düşük çözünürlük: kişi izi küçük.")
    if sample.brightness < params.low_brightness:
        notes.append("Yetersiz ışık.")
    if sample.blur_score is not None and sample.blur_score < params.blur_low:
        notes.append("Hareket bulanıklığı olabilir.")
    if sample.scene_diff >= params.scene_motion_high:
        notes.append("Kamera görüşü değişmiş olabilir.")
    if sample.near_border:
        notes.append("Kişi görüntü kenarına yakın.")
    return notes


def insufficient_frame(sample: TrackSample, params: AnalysisParams) -> bool:
    dark = sample.brightness < params.insufficient_brightness
    weak_pose = sample.pose_quality < params.low_pose_quality or sample.visible_keypoints < params.min_visible_keypoints
    return dark and weak_pose


def quality_payload(
    samples: list[TrackSample],
    *,
    sync_quality: str,
    review_status: str,
    params: AnalysisParams,
    extra_limitations: list[str] | None = None,
) -> tuple[dict, list[str]]:
    if not samples:
        quality = {
            "pose_quality": "unknown",
            "track_quality": "unknown",
            "video_quality": "unknown",
            "sync_quality": sync_quality,
            "motion_confidence": "not_applicable",
            "operator_review": review_status,
        }
        return quality, list(extra_limitations or [])

    pose_values = [s.pose_quality for s in samples]
    mean_pose = sum(pose_values) / len(pose_values)
    pose = pose_band(mean_pose, params)
    limitations: list[str] = []
    for sample in samples:
        for note in sample_limitations(sample, 0, params):
            if note not in limitations:
                limitations.append(note)
    if extra_limitations:
        for note in extra_limitations:
            if note not in limitations:
                limitations.append(note)

    video = "high"
    if any(s.brightness < params.insufficient_brightness or s.h < params.low_bbox_height_px for s in samples):
        video = "low"
    elif any(s.brightness < params.low_brightness or (s.blur_score is not None and s.blur_score < params.blur_low) for s in samples):
        video = "medium"

    track = "high"
    if any("kenarına yakın" in item or "Kamera görüşü" in item for item in limitations):
        track = "medium"
    if any("pose" in item.lower() for item in limitations):
        track = worse_band(track, "low")

    motion = "high"
    if pose != "high" or video == "low" or limitations:
        motion = "medium"
    if pose == "low" or video == "low":
        motion = "low"
    if review_status in ("INSUFFICIENT", "UNCERTAIN"):
        motion = "low"

    quality = {
        "pose_quality": pose,
        "track_quality": track,
        "video_quality": video,
        "sync_quality": sync_quality,
        "motion_confidence": motion,
        "operator_review": review_status,
    }
    return quality, limitations
