from __future__ import annotations

import math

from app.incident_analysis.analysis.types import ObservationDraft, TrackSample
from app.incident_analysis.configuration.settings import AnalysisParams
from app.incident_analysis.domain.enums import ObservationType, ReviewStatus

CONTACT_LIMITATION = "Görüntü üzerindeki yakınlık ve kutu çakışması temasın kanıtı değildir."


def iou(a: TrackSample, b: TrackSample) -> float:
    x1 = max(a.x1, b.x1)
    y1 = max(a.y1, b.y1)
    x2 = min(a.x2, b.x2)
    y2 = min(a.y2, b.y2)
    iw = x2 - x1
    ih = y2 - y1
    if iw <= 0 or ih <= 0:
        return 0.0
    inter = iw * ih
    area_a = max(0.0, a.w) * max(0.0, a.h)
    area_b = max(0.0, b.w) * max(0.0, b.h)
    union = area_a + area_b - inter
    if union <= 0:
        return 0.0
    return inter / union


def _align(a: list[TrackSample], b: list[TrackSample], tolerance_ms: int) -> list[tuple[TrackSample, TrackSample]]:
    """Eşzamanlı örnekleri eşler. Aradaki boşluğu doldurmaz."""

    pairs: list[tuple[TrackSample, TrackSample]] = []
    if not a or not b:
        return pairs
    j = 0
    for point in a:
        while j + 1 < len(b) and abs(b[j + 1].time_ms - point.time_ms) <= abs(b[j].time_ms - point.time_ms):
            j += 1
        if abs(b[j].time_ms - point.time_ms) <= tolerance_ms:
            pairs.append((point, b[j]))
    return pairs


def _body_distance(a: TrackSample, b: TrackSample) -> float:
    dist = math.hypot(a.cx - b.cx, a.cy - b.cy)
    return dist / max(1.0, (a.h + b.h) / 2.0)


def _sample_limb_fast(sample: TrackSample, params: AnalysisParams) -> bool:
    if sample.pose_quality < params.low_pose_quality:
        return False
    for value in (sample.wrist_body_per_s, sample.ankle_body_per_s):
        if value is not None and value >= params.limb_body_per_s:
            return True
    return False


def _window_draft(
    kind: str,
    ids: list[int],
    points: list[TrackSample],
    status: str,
    limitations: list[str] | None = None,
) -> ObservationDraft:
    return ObservationDraft(
        observation_type=kind,
        start_ms=min(p.time_ms for p in points),
        end_ms=max(p.time_ms for p in points),
        start_frame=min(p.frame_index for p in points),
        end_frame=max(p.frame_index for p in points),
        local_track_ids=ids,
        review_status=status,
        limitations=list(limitations or []),
    )


def pair_observations(
    tracks: dict[int, list[TrackSample]],
    params: AnalysisParams,
    tolerance_ms: int,
) -> list[ObservationDraft]:
    ids = sorted(tracks)
    drafts: list[ObservationDraft] = []
    for i, left_id in enumerate(ids):
        for right_id in ids[i + 1 :]:
            aligned = _align(tracks[left_id], tracks[right_id], tolerance_ms)
            if len(aligned) < 2:
                continue
            drafts.extend(_pair_windows(left_id, right_id, aligned, params))
    drafts.extend(_groups(tracks, params, tolerance_ms))
    drafts.extend(group_separation_observations(tracks, params, tolerance_ms))
    return drafts


def _pair_windows(
    left_id: int,
    right_id: int,
    aligned: list[tuple[TrackSample, TrackSample]],
    params: AnalysisParams,
) -> list[ObservationDraft]:
    drafts: list[ObservationDraft] = []
    start = 0
    while start < len(aligned):
        end = start
        while end + 1 < len(aligned) and aligned[end + 1][0].time_ms - aligned[start][0].time_ms < 500:
            end += 1
        window = aligned[start : end + 1]
        if len(window) >= 2 and window[-1][0].time_ms - window[0][0].time_ms >= params.min_sudden_ms:
            drafts.extend(_classify_window(left_id, right_id, window, params))
        start = end + 1 if end > start else start + 1
    span = aligned[-1][0].time_ms - aligned[0][0].time_ms
    if len(aligned) >= 2 and span >= params.min_motion_ms:
        for draft in _classify_window(left_id, right_id, aligned, params):
            if draft.observation_type in (ObservationType.APPROACH.value, ObservationType.SEPARATION.value):
                drafts.append(draft)
    return drafts


def _classify_window(
    left_id: int,
    right_id: int,
    window: list[tuple[TrackSample, TrackSample]],
    params: AnalysisParams,
) -> list[ObservationDraft]:
    distances = [_body_distance(a, b) for a, b in window]
    ious = [iou(a, b) for a, b in window]
    points = [pair[0] for pair in window] + [pair[1] for pair in window]
    start_d = distances[0]
    end_d = distances[-1]
    ids = [left_id, right_id]
    drafts: list[ObservationDraft] = []
    if end_d < start_d - params.approach_body and end_d < 2.2:
        drafts.append(_window_draft(ObservationType.APPROACH.value, ids, points, ReviewStatus.PENDING.value))
    if end_d > start_d + params.approach_body and start_d < 2.5:
        drafts.append(_window_draft(ObservationType.SEPARATION.value, ids, points, ReviewStatus.PENDING.value))

    limb = any(_sample_limb_fast(sample, params) for sample in points)
    close = (sum(distances) / len(distances)) < params.contact_distance_body
    overlap = max(ious) >= params.contact_iou
    pose_ok = min(s.pose_quality for s in points) >= params.low_pose_quality
    if close and overlap and limb and pose_ok:
        drafts.append(
            _window_draft(
                ObservationType.POSSIBLE_CONTACT.value,
                ids,
                points,
                ReviewStatus.PENDING.value,
                [CONTACT_LIMITATION],
            )
        )
    return drafts


def _groups(
    tracks: dict[int, list[TrackSample]],
    params: AnalysisParams,
    tolerance_ms: int,
) -> list[ObservationDraft]:
    if len(tracks) < params.cluster_min_people:
        return []
    times = sorted({sample.time_ms for samples in tracks.values() for sample in samples})
    if len(times) < 2:
        return []
    buckets: list[tuple[int, int, tuple[int, ...]]] = []
    for stamp in times:
        present: dict[int, TrackSample] = {}
        for track_id, samples in tracks.items():
            nearest = min(samples, key=lambda sample: abs(sample.time_ms - stamp))
            if abs(nearest.time_ms - stamp) <= tolerance_ms:
                present[track_id] = nearest
        ids = sorted(present)
        if len(ids) < params.cluster_min_people:
            continue
        close_ids = _close_component(ids, present, params.cluster_body)
        if len(close_ids) >= params.cluster_min_people:
            buckets.append((stamp, stamp, tuple(close_ids)))
    return _cluster_runs(buckets, tracks, params)


def _close_component(ids: list[int], present: dict[int, TrackSample], max_body: float) -> list[int]:
    parent = {track_id: track_id for track_id in ids}

    def find(track_id: int) -> int:
        while parent[track_id] != track_id:
            parent[track_id] = parent[parent[track_id]]
            track_id = parent[track_id]
        return track_id

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for i, left in enumerate(ids):
        for right in ids[i + 1 :]:
            if _body_distance(present[left], present[right]) <= max_body:
                union(left, right)
    groups: dict[int, list[int]] = {}
    for track_id in ids:
        groups.setdefault(find(track_id), []).append(track_id)
    if not groups:
        return []
    return max(groups.values(), key=len)


def _cluster_runs(
    buckets: list[tuple[int, int, tuple[int, ...]]],
    tracks: dict[int, list[TrackSample]],
    params: AnalysisParams,
) -> list[ObservationDraft]:
    if not buckets:
        return []
    drafts: list[ObservationDraft] = []
    run = [buckets[0]]
    for bucket in buckets[1:]:
        if bucket[2] == run[-1][2] and bucket[0] - run[-1][0] <= 700:
            run.append(bucket)
        else:
            drafts.extend(_emit_cluster(run, tracks, params))
            run = [bucket]
    drafts.extend(_emit_cluster(run, tracks, params))
    return drafts


def _emit_cluster(
    run: list[tuple[int, int, tuple[int, ...]]],
    tracks: dict[int, list[TrackSample]],
    params: AnalysisParams,
) -> list[ObservationDraft]:
    if len(run) < 2:
        return []
    start_ms = run[0][0]
    end_ms = run[-1][0]
    if end_ms - start_ms < params.min_motion_ms:
        return []
    ids = list(run[0][2])
    points = [tracks[track_id][0] for track_id in ids if tracks.get(track_id)]
    frames = [sample.frame_index for track_id in ids for sample in tracks[track_id] if start_ms <= sample.time_ms <= end_ms]
    if not points or not frames:
        return []
    draft = ObservationDraft(
        observation_type=ObservationType.CLUSTERING.value,
        start_ms=start_ms,
        end_ms=end_ms,
        start_frame=min(frames),
        end_frame=max(frames),
        local_track_ids=ids,
        review_status=ReviewStatus.PENDING.value,
        limitations=["Gruplaşma kişi izlerinin yakın durduğunu gösterir. Rol ataması yapılmaz."],
    )
    return [draft]


def group_separation_observations(
    tracks: dict[int, list[TrackSample]],
    params: AnalysisParams,
    tolerance_ms: int,
) -> list[ObservationDraft]:
    if len(tracks) < params.cluster_min_people:
        return []
    times = sorted({sample.time_ms for samples in tracks.values() for sample in samples})
    close_at: list[tuple[int, tuple[int, ...]]] = []
    spread_at: list[tuple[int, tuple[int, ...]]] = []
    for stamp in times:
        present: dict[int, TrackSample] = {}
        for track_id, samples in tracks.items():
            nearest = min(samples, key=lambda sample: abs(sample.time_ms - stamp))
            if abs(nearest.time_ms - stamp) <= tolerance_ms:
                present[track_id] = nearest
        ids = tuple(sorted(present))
        if len(ids) < params.cluster_min_people:
            continue
        distances = [
            _body_distance(present[left], present[right])
            for index, left in enumerate(ids)
            for right in ids[index + 1 :]
        ]
        if distances and all(distance <= params.cluster_body for distance in distances):
            close_at.append((stamp, ids))
        elif distances and (sum(distances) / len(distances)) >= params.cluster_body + 0.5:
            spread_at.append((stamp, ids))
    drafts: list[ObservationDraft] = []
    used: set[tuple[int, ...]] = set()
    for stamp, ids in close_at:
        if ids in used:
            continue
        for later, later_ids in spread_at:
            if later_ids != ids or later - stamp < params.min_motion_ms:
                continue
            frames = [
                sample.frame_index
                for track_id in ids
                for sample in tracks[track_id]
                if stamp <= sample.time_ms <= later
            ]
            if not frames:
                continue
            drafts.append(
                ObservationDraft(
                    observation_type=ObservationType.GROUP_SEPARATION.value,
                    start_ms=stamp,
                    end_ms=later,
                    start_frame=min(frames),
                    end_frame=max(frames),
                    local_track_ids=list(ids),
                    review_status=ReviewStatus.PENDING.value,
                    limitations=["Ayrılma, izlerin birbirinden uzaklaştığını gösterir. Rol ataması yapılmaz."],
                )
            )
            used.add(ids)
            break
    return drafts
