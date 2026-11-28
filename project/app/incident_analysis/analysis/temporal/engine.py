from __future__ import annotations

from app.incident_analysis.analysis.interaction.pairs import iou, pair_observations
from app.incident_analysis.analysis.motion.classify import motion_observations
from app.incident_analysis.analysis.quality.indicators import quality_payload
from app.incident_analysis.analysis.types import ObservationDraft, TrackSample
from app.incident_analysis.configuration.settings import AnalysisParams
from app.incident_analysis.domain.enums import ObservationType, ReviewStatus


def analyze_tracks(
    samples: list[TrackSample],
    *,
    frame_h: int,
    params: AnalysisParams | None = None,
    sync_quality: str = "unknown",
) -> list[ObservationDraft]:
    """Zaman aralığı üretir. Örnek olmayan aralıkta konum uydurmaz."""

    params = params or AnalysisParams()
    grouped: dict[int, list[TrackSample]] = {}
    for sample in samples:
        grouped.setdefault(sample.local_track_id, []).append(sample)
    for track_id in grouped:
        grouped[track_id].sort(key=lambda item: (item.time_ms, item.frame_index))

    drafts: list[ObservationDraft] = []
    for track_id, points in grouped.items():
        threshold = _gap_threshold(points, params)
        segments: list[list[TrackSample]] = []
        current: list[TrackSample] = []
        for point in points:
            if current and point.time_ms - current[-1].time_ms > threshold:
                segments.append(current)
                drafts.append(_missing(current[-1], point, track_id))
                current = [point]
            else:
                current.append(point)
        if current:
            segments.append(current)
        for segment in segments:
            drafts.extend(motion_observations(segment, params, frame_h))

    tolerance = _gap_threshold(samples, params) if samples else params.gap_floor_ms
    drafts.extend(pair_observations(grouped, params, tolerance_ms=max(80, min(tolerance, 400))))
    drafts = _merge(drafts, params.merge_gap_ms)
    drafts = [draft for draft in drafts if _keep(draft, params)]
    _attach_quality(drafts, grouped, params, sync_quality)
    drafts.sort(key=lambda item: (item.start_ms, item.observation_type, tuple(item.local_track_ids)))
    return drafts


def _gap_threshold(points: list[TrackSample], params: AnalysisParams) -> int:
    ordered = sorted(points, key=lambda item: item.time_ms)
    deltas = [
        right.time_ms - left.time_ms
        for left, right in zip(ordered, ordered[1:])
        if right.time_ms > left.time_ms
    ]
    if not deltas:
        return params.gap_floor_ms
    deltas.sort()
    median = deltas[len(deltas) // 2]
    return max(params.gap_floor_ms, int(params.gap_factor * median))


def _missing(previous: TrackSample, nxt: TrackSample, track_id: int) -> ObservationDraft:
    note = "Takip kaybı. Kayıp aralıkta hareket üretilmedi."
    if previous.near_border:
        note = "Kişi görüntüden çıkmış olabilir. Kayıp aralıkta hareket üretilmedi."
    return ObservationDraft(
        observation_type=ObservationType.MISSING_OBSERVATION.value,
        start_ms=previous.time_ms,
        end_ms=nxt.time_ms,
        start_frame=previous.frame_index,
        end_frame=nxt.frame_index,
        local_track_ids=[track_id],
        review_status=ReviewStatus.UNCERTAIN.value,
        limitations=[note],
    )


def _merge(drafts: list[ObservationDraft], max_gap_ms: int) -> list[ObservationDraft]:
    ordered = sorted(
        drafts,
        key=lambda item: (item.observation_type, tuple(sorted(item.local_track_ids)), item.review_status, item.start_ms),
    )
    merged: list[ObservationDraft] = []
    for draft in ordered:
        if merged:
            previous = merged[-1]
            same = (
                previous.observation_type == draft.observation_type
                and sorted(previous.local_track_ids) == sorted(draft.local_track_ids)
                and previous.review_status == draft.review_status
                and draft.start_ms - previous.end_ms <= max_gap_ms
            )
            if same:
                previous.end_ms = max(previous.end_ms, draft.end_ms)
                previous.end_frame = max(previous.end_frame, draft.end_frame)
                previous.start_frame = min(previous.start_frame, draft.start_frame)
                for note in draft.limitations:
                    if note not in previous.limitations:
                        previous.limitations.append(note)
                continue
        merged.append(draft)
    return merged


def _keep(draft: ObservationDraft, params: AnalysisParams) -> bool:
    duration = draft.end_ms - draft.start_ms
    if draft.observation_type == ObservationType.MISSING_OBSERVATION.value:
        return duration >= params.gap_floor_ms
    if draft.observation_type in (
        ObservationType.FALL_LIKE.value,
        ObservationType.POSSIBLE_CONTACT.value,
        ObservationType.SUDDEN_ARM.value,
        ObservationType.SUDDEN_LEG.value,
        ObservationType.DIRECTION_CHANGE.value,
    ):
        return duration >= params.min_sudden_ms
    return duration >= params.min_motion_ms


def _attach_quality(
    drafts: list[ObservationDraft],
    grouped: dict[int, list[TrackSample]],
    params: AnalysisParams,
    sync_quality: str,
) -> None:
    for draft in drafts:
        chosen: list[TrackSample] = []
        for track_id in draft.local_track_ids:
            for sample in grouped.get(track_id, []):
                if draft.start_ms <= sample.time_ms <= draft.end_ms:
                    chosen.append(sample)
        extra = list(draft.limitations)
        if _occluded(chosen, params):
            extra.append("Kişiler birbirinin önünden geçmiş veya kimlik belirsiz.")
        quality, limitations = quality_payload(
            chosen,
            sync_quality=sync_quality,
            review_status=draft.review_status,
            params=params,
            extra_limitations=extra,
        )
        draft.quality = quality
        draft.limitations = limitations


def _occluded(samples: list[TrackSample], params: AnalysisParams) -> bool:
    by_time: dict[int, list[TrackSample]] = {}
    for sample in samples:
        by_time.setdefault(sample.time_ms, []).append(sample)
    for bucket in by_time.values():
        for index, left in enumerate(bucket):
            for right in bucket[index + 1 :]:
                if left.local_track_id != right.local_track_id and iou(left, right) >= params.occlusion_iou:
                    return True
    return False
