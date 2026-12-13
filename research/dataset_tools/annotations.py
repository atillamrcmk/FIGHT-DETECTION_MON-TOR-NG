from __future__ import annotations

import json
from pathlib import Path


LABELS = {"NORMAL_INTERVAL", "VIOLENT_INTERVAL", "UNCERTAIN_INTERVAL", "UNOBSERVABLE_INTERVAL"}


class AnnotationError(ValueError):
    pass


class AnnotationRepository:
    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("", encoding="utf-8")

    def list_rows(self) -> list[dict]:
        rows = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
        return rows

    def save(self, row: dict) -> None:
        checked = _check(row)
        rows = [item for item in self.list_rows() if item["annotation_id"] != checked["annotation_id"]]
        rows.append(checked)
        text = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in rows)
        self.path.write_text(text, encoding="utf-8")

    def update(self, annotation_id: str, changes: dict) -> dict:
        rows = self.list_rows()
        found = None
        for item in rows:
            if item["annotation_id"] == annotation_id:
                found = dict(item)
                found.update(changes)
                break
        if found is None:
            raise AnnotationError("Etiket bulunamadı.")
        self.save(found)
        return found


def next_revision(existing: dict | None) -> int:
    if not existing:
        return 1
    return int(existing.get("revision") or 1) + 1


def _check(row: dict) -> dict:
    required = ("sample_id", "annotation_id", "label", "review_status", "annotation_source")
    missing = [key for key in required if key not in row]
    if missing:
        raise AnnotationError("Eksik alan: " + ", ".join(missing))
    if row["label"] not in LABELS:
        raise AnnotationError("Geçersiz aralık etiketi.")
    start = row.get("start_ms")
    end = row.get("end_ms")
    if start is not None and end is not None and int(end) < int(start):
        raise AnnotationError("Bitiş başlangıçtan küçük.")
    if start is not None and int(start) < 0:
        raise AnnotationError("Başlangıç negatif.")
    stored = dict(row)
    stored.setdefault("quality", "UNKNOWN")
    stored.setdefault("notes", "")
    stored.setdefault("review_status", "PENDING")
    if stored["review_status"] not in {"PENDING", "CONFIRMED"}:
        raise AnnotationError("review_status PENDING veya CONFIRMED olmalıdır.")
    return stored
