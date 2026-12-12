"""İkinci sürümün tek açılışlı testi: CHAD ve sekiz yeni MEVA kamerası.

Ölçüm kuralı skor üretilmeden yazıldı. CHAD olayı `VIOLENT` ise referanstır. `OTHER` (koşma, bisiklet,
düşme, top oyunu...) normal süre sayılır, oraya düşen öneri yanlış alarmdır. `UNSURE` süresi puanlanmaz.
Birinci sürümün SlowFast profili aynı özelliklerle (full/roi görünümü aynıdır) yan yana ölçülür.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from research.evaluation.locks import sha256_bytes
from research.long_video import protocol
from research.long_video.data_v2 import RAW, chad_intervals, meva_videos
from research.long_video.events import EventParams, detect
from research.long_video.extract_v2 import CONFIG, JOBS, videos_stage
from research.long_video.job import JobError, curve, load_features, now, read_json, write_json
from research.long_video.metrics import evaluate, temporal_map, wilson
from research.long_video.models import PACKAGE, FusionExtractor, LinearHead, load_extractor, load_head, pick_device
from research.long_video.train_v2 import pack, proposals, window_labels

LABELS = Path("research/datasets/splits/long_video_chad_labels_v1.json")
PROFILE = Path("research/configs/long_video_v2.json")
OUT = Path("research/results/LONG-VIDEO/test_v2.json")


def subtract(span: list[float], holes: list[list[float]]) -> list[list[float]]:
    parts = [list(span)]
    for low, high in holes:
        parts = [piece for a, b in parts for piece in ([a, min(b, low)], [max(a, high), b]) if piece[1] > piece[0]]
    return parts


def chad_videos(root: Path) -> list[dict]:
    labels = read_json(root / LABELS)["events"]
    videos = []
    for path in sorted((root / RAW / "chad/videos").glob("*_1.mp4")):
        spans = chad_intervals(root, path.stem)
        kinds = [labels[f"{path.stem}#{order}"] for order in range(len(spans))]
        videos.append(
            {
                "video_id": f"CHAD_{path.stem}",
                "dataset": "chad",
                "path": path.relative_to(root).as_posix(),
                "references": protocol._merge([tuple(s) for s, k in zip(spans, kinds) if k == "VIOLENT"], 1.0),
                "scored": subtract([0.0, round(protocol._duration(path), 3)], [s for s, k in zip(spans, kinds) if k == "UNSURE"]),
            }
        )
    return videos


class OldSlowFast:
    """Birinci sürümün donmuş başlığı, fusion_v2 özelliğinin SlowFast bölümünde."""

    def __init__(self) -> None:
        self.head = LinearHead(PACKAGE / "heads/slowfast_r50_busvid.npz")

    def __call__(self, features: np.ndarray) -> np.ndarray:
        return self.head(features[:, : FusionExtractor.SLOWFAST_DIM])


def measure(videos: list[dict], curves: list[tuple], events: dict) -> dict:
    params = EventParams(**events)
    found = [detect(values, step, params, duration_s=end_s) for values, step, end_s in curves]
    ranked = [proposals(values, end_s, params.smooth_s) for values, _step, end_s in curves]

    def part(name):
        keep = [i for i, v in enumerate(videos) if name is None or (v["dataset"] == "chad") == (name == "chad")]
        return [videos[i] for i in keep], [found[i] for i in keep], [ranked[i] for i in keep]

    chad, normal = part("chad"), part("meva")
    result = evaluate(pack(chad[0], chad[1]), 0.3)
    hours = sum(b - a for v in normal[0] for a, b in v["scored"]) / 3600
    alarms = sum(len(p) for p in normal[1])
    touched = round(result["any_overlap_recall"] * result["reference_events"])
    return {
        "chad": result,
        "chad_any_overlap": {"caught": touched, "total": result["reference_events"], "interval_95": wilson(touched, result["reference_events"])},
        "chad_temporal_map": temporal_map(pack(chad[0], chad[2])),
        "chad_review_share": result["suggested_review_s"] / 3600 / result["scored_hours"],
        "meva": {
            "hours": hours,
            "false_alarms": alarms,
            "per_hour": alarms / hours,
            "per_video": {v["video_id"]: len(p) for v, p in zip(normal[0], normal[1])},
            "review_share": sum(i["end_s"] - i["start_s"] for p in normal[1] for i in p) / 3600 / hours,
        },
        "predictions": {v["video_id"]: p for v, p in zip(videos, found)},
    }


def window_auc(root: Path, videos: list[dict], curves: list[tuple]) -> float:
    from sklearn.metrics import roc_auc_score

    truth, score = [], []
    for video, (values, _step, _end) in zip(videos, curves):
        data = load_features(root / JOBS / video["video_id"])
        labels = window_labels(data, video)
        for index in np.flatnonzero(labels >= 0):
            truth.append(labels[index])
            score.append(values[index])
    return float(roc_auc_score(truth, score))


def run(root: Path) -> dict:
    if (root / OUT).is_file():
        raise JobError("İkinci test bir kez açıldı. Sonuç test_v2.json dosyasındadır.")
    frozen = read_json(root / PROFILE)
    head_path = PACKAGE / "heads" / frozen["profiles"]["v2_tarama"]["scorer"]["head"]
    if sha256_bytes(head_path) != frozen["head_sha256"]:
        raise JobError("Başlık dosyası dondurulduğu hâlde değil.")
    videos = chad_videos(root) + meva_videos(root, "test")
    videos_stage(root, videos, load_extractor(CONFIG, pick_device()))
    device = pick_device()
    models = {}
    settings = {name: (load_head(item["scorer"], device), item["scorer"], item["events"]) for name, item in frozen["profiles"].items()}
    old = read_json(root / protocol.CONFIG)["profiles"]
    for name in ("slowfast_r50_dengeli", "slowfast_r50_tarama"):
        settings["v1_" + name] = (OldSlowFast(), old[name]["scorer"], old[name]["events"])
    for name, (head, scorer, events) in settings.items():
        curves = [curve(root / JOBS / v["video_id"], scorer, head) for v in videos]
        models[name] = {**measure(videos, curves, events), "window_auc": window_auc(root, videos, curves)}
    result = {
        "opened_at": now(),
        "profile_sha256": sha256_bytes(root / PROFILE),
        "labels_sha256": sha256_bytes(root / LABELS),
        "videos": [{k: v[k] for k in ("video_id", "references", "scored")} for v in videos],
        "models": models,
    }
    write_json(root / OUT, result)
    return {name: {k: v for k, v in item.items() if k != "predictions"} for name, item in models.items()}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(run(Path.cwd()), ensure_ascii=False, indent=1))
