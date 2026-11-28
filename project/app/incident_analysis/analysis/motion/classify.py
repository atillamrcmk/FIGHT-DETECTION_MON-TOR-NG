from __future__ import annotations

import math

from app.incident_analysis.analysis.types import ObservationDraft, TrackSample
from app.incident_analysis.configuration.settings import AnalysisParams
from app.incident_analysis.domain.enums import ObservationType, ReviewStatus


def _draft(kind: str, points: list[TrackSample], status: str, limitations: list[str] | None = None) -> ObservationDraft:
    return ObservationDraft(
        observation_type=kind,
        start_ms=points[0].time_ms,
        end_ms=points[-1].time_ms,
        start_frame=points[0].frame_index,
        end_frame=points[-1].frame_index,
        local_track_ids=[points[0].local_track_id],
        review_status=status,
        limitations=list(limitations or []),
    )


def _speed(a: TrackSample, b: TrackSample) -> float | None:
    dt = (b.time_ms - a.time_ms) / 1000.0
    if dt <= 0:
        return None
    dist = math.hypot(b.cx - a.cx, b.cy - a.cy)
    height = max(1.0, (a.h + b.h) / 2.0)
    return (dist / height) / dt


def _angle(a: TrackSample, b: TrackSample) -> float | None:
    vx = b.cx - a.cx
    vy = b.cy - a.cy
    if math.hypot(vx, vy) < 1.0:
        return None
    return math.degrees(math.atan2(vy, vx))


def _angle_delta(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return d if d <= 180.0 else 360.0 - d


def _runs(points: list[TrackSample], labels: list[str]) -> list[tuple[str, list[TrackSample]]]:
    if not points:
        return []
    out: list[tuple[str, list[TrackSample]]] = []
    current = labels[0]
    bucket = [points[0], points[1]] if len(points) > 1 else [points[0]]
    for index in range(1, len(labels)):
        if labels[index] == current:
            bucket.append(points[index + 1])
        else:
            out.append((current, bucket))
            current = labels[index]
            bucket = [points[index], points[index + 1]]
    out.append((current, bucket))
    return out


def motion_observations(segment: list[TrackSample], params: AnalysisParams, frame_h: int) -> list[ObservationDraft]:
    if len(segment) < 2:
        return []
    if all(s.pose_quality < params.low_pose_quality and s.brightness < params.insufficient_brightness for s in segment):
        return [
            _draft(
                ObservationType.UNCERTAIN_MOTION.value,
                segment,
                ReviewStatus.INSUFFICIENT.value,
                ["Görüntü yetersiz olduğu için hareket türü üretilmedi."],
            )
        ]

    camera_shift = sum(1 for s in segment if s.scene_diff >= params.scene_motion_high) >= max(1, len(segment) // 2)
    speeds: list[float | None] = []
    labels: list[str] = []
    for left, right in zip(segment, segment[1:]):
        speed = _speed(left, right)
        speeds.append(speed)
        if speed is None or camera_shift:
            labels.append("uncertain")
        elif speed < params.stopped_body_per_s:
            labels.append(ObservationType.STOPPED.value)
        elif speed < params.running_body_per_s:
            labels.append(ObservationType.WALKING.value)
        else:
            labels.append(ObservationType.RUNNING_LIKE.value)

    drafts: list[ObservationDraft] = []
    for label, points in _runs(segment, labels):
        duration = points[-1].time_ms - points[0].time_ms
        if label == "uncertain":
            if camera_shift and duration >= params.min_motion_ms:
                drafts.append(
                    _draft(
                        ObservationType.UNCERTAIN_MOTION.value,
                        points,
                        ReviewStatus.UNCERTAIN.value,
                        ["Kamera hareketi kişi hareketinden ayrılamadı."],
                    )
                )
            continue
        if label == ObservationType.STOPPED.value and duration >= int(params.inactivity_seconds * 1000):
            drafts.append(_draft(ObservationType.INACTIVITY.value, points, ReviewStatus.PENDING.value))
        elif duration >= params.min_motion_ms:
            drafts.append(_draft(label, points, ReviewStatus.PENDING.value))

    drafts.extend(_direction(segment, speeds, params, camera_shift))
    drafts.extend(_limbs(segment, params))
    drafts.extend(_posture_and_fall(segment, params))
    drafts.extend(_near_ground(segment, params, frame_h))
    return drafts


def _direction(
    segment: list[TrackSample],
    speeds: list[float | None],
    params: AnalysisParams,
    camera_shift: bool,
) -> list[ObservationDraft]:
    if camera_shift or len(segment) < 3:
        return []
    drafts: list[ObservationDraft] = []
    for index in range(len(segment) - 2):
        left_speed = speeds[index]
        right_speed = speeds[index + 1]
        if left_speed is None or right_speed is None:
            continue
        if left_speed < params.stopped_body_per_s or right_speed < params.stopped_body_per_s:
            continue
        a1 = _angle(segment[index], segment[index + 1])
        a2 = _angle(segment[index + 1], segment[index + 2])
        if a1 is None or a2 is None:
            continue
        if _angle_delta(a1, a2) < params.direction_deg:
            continue
        window = segment[index : index + 3]
        drafts.append(_draft(ObservationType.DIRECTION_CHANGE.value, window, ReviewStatus.PENDING.value))
    return drafts


def _limb_speed(sample: TrackSample, previous: TrackSample, value: float | None) -> float | None:
    if value is None:
        return None
    dt = (sample.time_ms - previous.time_ms) / 1000.0
    if dt <= 0:
        return None
    height = max(1.0, (sample.h + previous.h) / 2.0)
    return (value / height) / dt


def _limbs(segment: list[TrackSample], params: AnalysisParams) -> list[ObservationDraft]:
    drafts: list[ObservationDraft] = []
    arm_run: list[TrackSample] = []
    leg_run: list[TrackSample] = []

    def flush(kind: str, run: list[TrackSample]) -> None:
        if len(run) >= 2 and run[-1].time_ms - run[0].time_ms >= params.min_sudden_ms:
            drafts.append(_draft(kind, run, ReviewStatus.PENDING.value))

    for previous, sample in zip(segment, segment[1:]):
        arm = sample.wrist_body_per_s
        if arm is None:
            arm = _limb_speed(sample, previous, sample.wrist_speed_px)
        leg = sample.ankle_body_per_s
        if leg is None:
            leg = _limb_speed(sample, previous, sample.ankle_speed_px)
        if arm is not None and arm >= params.limb_body_per_s and sample.pose_quality >= params.low_pose_quality:
            arm_run = arm_run or [previous]
            arm_run.append(sample)
        else:
            flush(ObservationType.SUDDEN_ARM.value, arm_run)
            arm_run = []
        if leg is not None and leg >= params.limb_body_per_s and sample.pose_quality >= params.low_pose_quality:
            leg_run = leg_run or [previous]
            leg_run.append(sample)
        else:
            flush(ObservationType.SUDDEN_LEG.value, leg_run)
            leg_run = []
    flush(ObservationType.SUDDEN_ARM.value, arm_run)
    flush(ObservationType.SUDDEN_LEG.value, leg_run)
    return drafts


def _posture_and_fall(segment: list[TrackSample], params: AnalysisParams) -> list[ObservationDraft]:
    drafts: list[ObservationDraft] = []
    emitted_fall = False
    for index, sample in enumerate(segment):
        for earlier in range(index - 1, -1, -1):
            previous = segment[earlier]
            span = sample.time_ms - previous.time_ms
            if span > 600 or span <= 0:
                break
            drop = (sample.cy - previous.cy) / max(1.0, previous.h)
            aspect_delta = sample.aspect - previous.aspect
            window = segment[earlier : index + 1]
            if drop >= params.fall_drop_body and aspect_delta >= params.fall_aspect_delta and span >= params.min_fall_ms:
                drafts.append(
                    _draft(
                        ObservationType.FALL_LIKE.value,
                        window,
                        ReviewStatus.PENDING.value,
                        ["Düşme benzeri hareket tek başına düşme kararı değildir."],
                    )
                )
                emitted_fall = True
                break
            if (
                not emitted_fall
                and abs(aspect_delta) >= params.posture_aspect_delta
                and drop < params.fall_drop_body
                and span >= params.min_motion_ms
            ):
                drafts.append(_draft(ObservationType.POSTURE_CHANGE.value, window, ReviewStatus.PENDING.value))
                break
    return drafts


def _near_ground(segment: list[TrackSample], params: AnalysisParams, frame_h: int) -> list[ObservationDraft]:
    if frame_h <= 0:
        return []
    run: list[TrackSample] = []
    drafts: list[ObservationDraft] = []

    def flush(bucket: list[TrackSample]) -> None:
        if len(bucket) >= 2 and bucket[-1].time_ms - bucket[0].time_ms >= params.min_fall_ms:
            drafts.append(
                _draft(
                    ObservationType.NEAR_GROUND.value,
                    bucket,
                    ReviewStatus.PENDING.value,
                    ["Yere yakınlık kamera açısına bağlıdır."],
                )
            )

    limit = params.near_ground_y * float(frame_h)
    for sample in segment:
        low = sample.y2 >= limit and sample.aspect >= params.near_ground_aspect
        if low:
            run.append(sample)
        else:
            flush(run)
            run = []
    flush(run)
    return drafts
