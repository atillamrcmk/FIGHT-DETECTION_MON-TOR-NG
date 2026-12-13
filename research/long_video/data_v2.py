"""İkinci sürümün eğitim, geliştirme ve test ayrımı.

Ayrım ve etiketler, yeni videolarda hiçbir skor üretilmeden yazıldı:
- Eğitim: Bus Violence, VID ve AIRTLab eğitim klipleri, UT-Interaction, BEHAVE, CAVIAR,
  MEVA eğitim kameraları ve birinci testin dört MEVA kamerası. Birinci test açıldığı için
  onun videoları artık geliştirme verisidir ve bağımsız kanıt sayılmaz.
- Test: CHAD'ın tamamı (başka kurum, başka yer, eğitimde hiç yok) ve sekiz yeni MEVA kamerası.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from research.evaluation.locks import load_json, sha256_bytes
from research.long_video import protocol

UT_VIOLENT = {2: "kick", 4: "punch", 5: "push"}
RAW = Path("research/datasets/raw")


def ut_videos(root: Path) -> list[dict]:
    import xlrd

    book = xlrd.open_workbook(str(root / RAW / "ut_interaction/ut-interaction_labels_110912.xls"))
    spans: dict[str, list] = {}
    for sheet, shift in ((book.sheets()[0], 1), (book.sheets()[1], 0)):
        for number in range(2, sheet.nrows):
            row = sheet.row_values(number)
            if not str(row[shift]).startswith("seq"):
                continue
            action, first, last = (int(value) for value in row[shift + 1 : shift + 4])
            item = spans.setdefault(row[shift], [])
            if action in UT_VIOLENT:
                item.append((first / 30.0, (last + 1) / 30.0))
    videos = []
    for number in range(1, 21):
        path = RAW / f"ut_interaction/set{1 if number <= 10 else 2}/seq{number}.avi"
        videos.append(
            {
                "video_id": f"UT_seq{number}",
                "dataset": "ut_set1" if number <= 10 else "ut_set2",
                "path": path.as_posix(),
                "references": protocol._merge(spans[f"seq{number}"], 1.0),
                "scored": [[0.0, round(protocol._duration(root / path), 3)]],
            }
        )
    return videos


def meva_videos(root: Path, split: str) -> list[dict]:
    videos = []
    for path in sorted((root / RAW / "meva_v2" / split).glob("*.avi")):
        videos.append(
            {
                "video_id": "MEVA2_" + path.name.removesuffix(".r13.avi"),
                "dataset": "meva_" + split,
                "camera": path.name.split(".")[-3],
                "path": path.relative_to(root).as_posix(),
                "references": [],
                "scored": [[0.0, round(protocol._duration(path), 3)]],
                "presumed_normal": True,
            }
        )
    return videos


def development(root: Path) -> list[dict]:
    old = [{**video, "references": video["references"]} for split in ("development", "test") for video in protocol.load(root, split)]
    return old + ut_videos(root) + meva_videos(root, "train")


def clip_rows(root: Path) -> list[dict]:
    """Eğitilebilir kısa klipler. Kilitli satırlar mevcut denetimlerden geçemez."""
    from research.runner.cctv01 import bus_rows, vid_rows

    rows = []
    for name, items in (
        ("bus_violence", bus_rows(root)),
        ("vid_blurred", vid_rows(root, load_json(root / "research/datasets/splits/vid_development_protocol_v2.json"))),
    ):
        rows += [{"id": r["sample_id"], "dataset": name, "path": r["video_path"], "label": int(r["normalized_label"] == "VIOLENT")} for r in items]
    for line in (root / "research/datasets/manifests/airtlab.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["split"] == "train":
            path = root / RAW / "airtlab" / row["relative_path"].replace("\\", "/")
            rows.append({"id": row["sample_id"], "dataset": "airtlab", "path": str(path), "label": int(row["label"] == "VIOLENT")})
    return rows


def chad_intervals(root: Path, stem: str) -> list[list[float]]:
    flags = np.load(root / RAW / f"chad/labels/{stem}.npy", allow_pickle=False).astype(int).ravel()
    edge = np.flatnonzero(np.diff(np.r_[0, flags, 0]))
    return [[round(a / 30.0, 3), round(b / 30.0, 3)] for a, b in zip(edge[::2], edge[1::2])]


def digest(root: Path, videos: list[dict]) -> list[dict]:
    return [{**video, "sha256": video.get("sha256") or sha256_bytes(root / video["path"])} for video in videos]
