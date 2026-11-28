from __future__ import annotations

from app.incident_analysis.domain.entities import IncidentEvent

CONFLICT_PAIRS = {
    frozenset({"POSSIBLE_CONTACT", "SEPARATION"}),
    frozenset({"APPROACH", "SEPARATION"}),
    frozenset({"CLUSTERING", "GROUP_SEPARATION"}),
    frozenset({"INACTIVITY", "RUNNING_LIKE"}),
    frozenset({"STOPPED", "RUNNING_LIKE"}),
}


def track_keys(event: IncidentEvent) -> set[tuple[str, int]]:
    keys: set[tuple[str, int]] = set()
    for source_id in event.source_ids:
        for ref in event.related_track_ids:
            if not ref.startswith("TRACK-"):
                continue
            try:
                keys.add((source_id, int(ref.split("-", 1)[1])))
            except ValueError:
                continue
    return keys


def relate_events(
    events: list[IncidentEvent],
    confirmed_source_ids: set[str],
    groups: list[set[tuple[str, int]]],
) -> None:
    """Çelişen kamera kayıtlarının ikisini de tutar. Birini seçmez."""

    for index, left in enumerate(events):
        for right in events[index + 1 :]:
            if left.end_ms < right.start_ms or right.end_ms < left.start_ms:
                continue
            if set(left.source_ids) == set(right.source_ids):
                continue
            if not set(left.source_ids).issubset(confirmed_source_ids):
                continue
            if not set(right.source_ids).issubset(confirmed_source_ids):
                continue
            linked = _linked(left, right, groups)
            pair = frozenset({left.event_type, right.event_type})
            if pair in CONFLICT_PAIRS:
                kind = "linked_track_conflict" if linked else "camera_conflict_unlinked_identity"
            elif left.event_type == right.event_type and linked:
                kind = "supports"
            elif left.event_type == right.event_type:
                kind = "time_overlap_identity_unlinked"
            else:
                continue
            left.relations.append({"event_id": right.event_id, "relation": kind})
            right.relations.append({"event_id": left.event_id, "relation": kind})


def _linked(left: IncidentEvent, right: IncidentEvent, groups: list[set[tuple[str, int]]]) -> bool:
    left_keys = track_keys(left)
    right_keys = track_keys(right)
    for group in groups:
        if (left_keys & group) and (right_keys & group):
            return True
    return False
