"""İnsan kararı kaydı. Karar silinmez, yenisi eklenir. Model skoru karar sayılmaz."""

from __future__ import annotations

import json
from pathlib import Path

from research.long_video.job import JobError, now, read_json, write_csv


DECISIONS = {
    "ONAY": "İncelemeci aralıkta olası fiziksel şiddet gördü",
    "RET": "İncelemeci aralıkta fiziksel şiddet görmedi",
    "BELIRSIZ": "Görüntü karar vermeye yetmiyor",
}
PENDING = "BEKLIYOR"


def _guard(text: str) -> str:
    """Not alanında kişiye rol veya kusur yükleyen ifadeyi reddeder (olay inceleme kuralı)."""
    from app.incident_analysis.application.text_guard import reject_role_language
    from app.incident_analysis.domain.errors import IncidentError

    try:
        return reject_role_language(text)
    except IncidentError as exc:
        raise JobError(str(exc)) from exc


def history(folder: Path) -> list[dict]:
    path = Path(folder) / "review.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def decide(folder: Path, event_id: str, decision: str, reviewer: str, note: str = "") -> dict:
    folder = Path(folder)
    if decision not in DECISIONS:
        raise JobError(f"Geçersiz karar: {decision}. Seçenekler: {', '.join(DECISIONS)}")
    if not reviewer.strip():
        raise JobError("İncelemeci adı veya sicil kodu zorunludur.")
    events = {event["event_id"]: event for event in read_json(folder / "events.json")["events"]}
    if event_id not in events:
        raise JobError(f"Aralık bulunamadı: {event_id}")
    event = events[event_id]
    row = {
        "event_id": event_id,
        "decision": decision,
        "reviewer": reviewer.strip(),
        "note": _guard(note.strip()),
        "decided_at": now(),
        "source_sha256": event["source_sha256"],
        "start_s": event["start_s"],
        "end_s": event["end_s"],
    }
    with (folder / "review.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    write_event_table(folder)
    return row


def reviewed_events(folder: Path) -> list[dict]:
    latest = {row["event_id"]: row for row in history(folder)}
    rows = []
    for event in read_json(Path(folder) / "events.json")["events"]:
        last = latest.get(event["event_id"], {})
        rows.append(
            {
                **event,
                "review_status": last.get("decision", PENDING),
                "reviewer": last.get("reviewer", ""),
                "review_note": last.get("note", ""),
                "reviewed_at": last.get("decided_at", ""),
            }
        )
    return rows


def write_event_table(folder: Path) -> None:
    fields = [
        "order", "event_id", "category", "source_file", "start", "end", "start_s", "end_s", "duration_s", "score",
        "clip_file", "review_status", "reviewer", "review_note", "reviewed_at", "source_sha256",
    ]
    write_csv(Path(folder) / "events.csv", reviewed_events(folder), fields)
