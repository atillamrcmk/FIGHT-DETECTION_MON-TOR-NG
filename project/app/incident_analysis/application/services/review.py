from __future__ import annotations

from app.incident_analysis.domain.entities import TrackGroup
from app.incident_analysis.domain.enums import ReviewStatus
from app.incident_analysis.domain.errors import IncidentError
from app.incident_analysis.infrastructure.clock import now_iso
from app.incident_analysis.infrastructure.storage.repository import IncidentRepository


class TrackReviewService:
    """Kamera izlerini yalnızca operatör kararıyla aynı geçici etiket altında toplar."""

    def __init__(self, repo: IncidentRepository, operator: str) -> None:
        self.repo = repo
        self.operator = operator

    def merge(self, incident_id: str, row_ids: list[int], note: str = "") -> TrackGroup:
        if len(row_ids) < 2:
            raise IncidentError("Birleştirmek için en az iki iz gerekir.")
        tracks = []
        for row_id in row_ids:
            track = self.repo.get_track(row_id)
            if track is None or track.incident_id != incident_id:
                raise IncidentError("Seçilen iz bu olaya ait değil.")
            tracks.append(track)
        label = sorted(track.person_label for track in tracks)[0]
        text = note.strip() or "Operatör bu izleri aynı geçici etiket altında birleştirdi. Bu kimlik tespiti değildir."
        with self.repo.transaction():
            group_id = self.repo.allocate_group_id(incident_id)
            group = TrackGroup(
                group_id=group_id,
                incident_id=incident_id,
                label=label,
                note=text,
                member_row_ids=list(row_ids),
                created_at=now_iso(),
                operator_name=self.operator,
            )
            self.repo.insert_group(group)
            self.repo.add_review_op(
                incident_id,
                "merge",
                {"group_id": group_id, "member_row_ids": list(row_ids), "label": label, "note": text},
                self.operator,
            )
            self.repo.audit(self.operator, "track.merge", {"group_id": group_id, "rows": row_ids}, incident_id)
        return group

    def split(self, incident_id: str, group_id: str) -> None:
        groups = [group for group in self.repo.list_groups(incident_id) if group.group_id == group_id]
        if not groups:
            raise IncidentError("İz grubu bulunamadı.")
        group = groups[0]
        with self.repo.transaction():
            self.repo.add_review_op(
                incident_id,
                "split",
                {
                    "group_id": group.group_id,
                    "member_row_ids": group.member_row_ids,
                    "label": group.label,
                    "note": group.note,
                    "created_at": group.created_at,
                },
                self.operator,
            )
            self.repo.delete_group(group_id)
            self.repo.audit(self.operator, "track.split", {"group_id": group_id}, incident_id)

    def undo(self, incident_id: str) -> str:
        operation = self.repo.latest_open_review_op(incident_id)
        if operation is None:
            raise IncidentError("Geri alınacak iz işlemi yok.")
        payload = operation["payload"]
        with self.repo.transaction():
            if operation["op_type"] == "merge":
                self.repo.delete_group(payload["group_id"])
            elif operation["op_type"] == "split":
                self.repo.insert_group(
                    TrackGroup(
                        group_id=payload["group_id"],
                        incident_id=incident_id,
                        label=payload["label"],
                        note=payload["note"],
                        member_row_ids=list(payload["member_row_ids"]),
                        created_at=payload.get("created_at") or now_iso(),
                        operator_name=self.operator,
                    )
                )
            else:
                raise IncidentError("Bu işlem geri alınamıyor.")
            self.repo.mark_review_op_undone(int(operation["op_id"]))
            self.repo.audit(self.operator, "track.undo", {"op_id": operation["op_id"]}, incident_id)
        return str(operation["op_type"])


class EventReviewService:
    def __init__(self, repo: IncidentRepository, operator: str) -> None:
        self.repo = repo
        self.operator = operator

    def decide(self, event_id: str, status: str, note: str = "", action_label: str | None = None) -> None:
        allowed = {
            ReviewStatus.CONFIRMED.value,
            ReviewStatus.REJECTED.value,
            ReviewStatus.UNCERTAIN.value,
            ReviewStatus.PENDING.value,
            ReviewStatus.INSUFFICIENT.value,
        }
        if status not in allowed:
            raise IncidentError("Geçersiz inceleme durumu.")
        event = self.repo.get_event(event_id)
        if event is None:
            raise IncidentError("Olay kaydı bulunamadı.")
        if action_label and status != ReviewStatus.CONFIRMED.value:
            raise IncidentError("Kesin hareket ifadesi yalnızca operatör doğrulamasından sonra eklenebilir.")
        with self.repo.transaction():
            self.repo.update_event(event_id, review_status=status)
            for observation in self.repo.list_observations(event.incident_id):
                same = (
                    observation.source_id in event.source_ids
                    and observation.observation_type == event.event_type
                    and observation.start_ms == event.start_ms
                    and observation.end_ms == event.end_ms
                )
                if same:
                    self.repo.update_observation_status(observation.observation_id, status)
            if note.strip() or action_label:
                self.repo.add_annotation(
                    event.incident_id,
                    note.strip(),
                    self.operator,
                    event_id=event_id,
                    action_label=action_label.strip() if action_label else None,
                )
            self.repo.audit(
                self.operator,
                "event.review",
                {"event_id": event_id, "status": status, "action_label": action_label or ""},
                event.incident_id,
            )
