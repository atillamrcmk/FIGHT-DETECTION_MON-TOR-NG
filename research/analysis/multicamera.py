"""Aynı olayın iki kamerasını karşılaştırır. Zaman eşlemesi varsayılmaz. Kimlik eşlemesi yok."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from research.experiments.exp001_baseline.evaluate import dump_json
from research.experiments.exp001_baseline.metrics import classification_metrics
from research.experiments.exp002_threshold.search import load_split


def _pairs(rows: list[dict]) -> list[tuple[dict, dict]]:
    grouped = defaultdict(list)
    for row in rows:
        grouped[row["incident_group_id"]].append(row)
    pairs = []
    for items in grouped.values():
        if len(items) != 2:
            continue
        ordered = sorted(items, key=lambda item: item["camera_id"])
        pairs.append((ordered[0], ordered[1]))
    return pairs


def _camera_metrics(rows: list[dict]) -> dict:
    by_camera = defaultdict(list)
    for row in rows:
        by_camera[row["camera_id"]].append(row)
    output = {}
    for camera, items in sorted(by_camera.items()):
        metrics = classification_metrics([item["label"] for item in items], [item["prediction"] for item in items])
        scores = [float(item["max_risk_score"]) for item in items]
        output[camera] = {
            "n": len(items),
            "f1": metrics["f1"],
            "balanced_accuracy": metrics["balanced_accuracy"],
            "precision": metrics["precision"],
            "recall": metrics["recall"],
            "mean_max_risk": sum(scores) / len(scores),
        }
    return output


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    quality_path = root / "research" / "datasets" / "quality_reports" / "airtlab_quality.jsonl"
    quality = {
        json.loads(line)["sample_id"]: json.loads(line)
        for line in quality_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }
    report = {"synchronization": "Doğrulanmadı. Kameralar ortak zaman çizelgesine zorlanmadı.", "splits": {}}
    for split in ("train", "validation"):
        rows = load_split(source / f"{split}_predictions.csv")
        pairs = _pairs(rows)
        agree = sum(1 for left, right in pairs if left["prediction"] == right["prediction"])
        both_correct = sum(
            1 for left, right in pairs if left["prediction"] == left["label"] and right["prediction"] == right["label"]
        )
        gaps = [abs(float(left["max_risk_score"]) - float(right["max_risk_score"])) for left, right in pairs]
        quality_gaps = []
        for left, right in pairs:
            q1 = quality.get(left["sample_id"], {})
            q2 = quality.get(right["sample_id"], {})
            if "blur_laplacian_mean" in q1 and "blur_laplacian_mean" in q2:
                quality_gaps.append(abs(float(q1["blur_laplacian_mean"]) - float(q2["blur_laplacian_mean"])))
        report["splits"][split] = {
            "pairs": len(pairs),
            "prediction_agreement": agree,
            "both_correct": both_correct,
            "mean_abs_max_risk_gap": sum(gaps) / len(gaps) if gaps else None,
            "mean_abs_blur_gap": sum(quality_gaps) / len(quality_gaps) if quality_gaps else None,
            "cameras": _camera_metrics(rows),
            "missing_pair_groups": len({row["incident_group_id"] for row in rows}) - len(pairs),
        }
    out = root / "research" / "results" / "MULTICAMERA"
    out.mkdir(parents=True, exist_ok=True)
    dump_json(out / "camera_report.json", report)
    phase = root / "research" / "phase_12"
    phase.mkdir(parents=True, exist_ok=True)
    val = report["splits"]["validation"]
    text = f"""# Çok kameralı inceleme

Zaman senkronizasyonu ölçülmedi. Aynı dosya adının iki kamera klasöründe bulunması, AIRTLab eşlemesi olarak kullanıldı. Kareler hizalanmadı. Kişiler kameralar arasında eşleştirilmedi.

Doğrulama: {val['pairs']} çift, tahmin uyumu {val['prediction_agreement']}/{val['pairs']}, ikisi doğru {val['both_correct']}. Maksimum risk mutlak farkının ortalaması {val['mean_abs_max_risk_gap']:.3f}. Bulanıklık mutlak farkının ortalaması {val['mean_abs_blur_gap']:.3f}.

Eksik çift sayısı: {val['missing_pair_groups']}.

Ayrıntı: `research/results/MULTICAMERA/camera_report.json`.
"""
    (phase / "MULTICAMERA_REVIEW.md").write_text(text, encoding="utf-8")
    print("multicamera", val["prediction_agreement"])


if __name__ == "__main__":
    main()
