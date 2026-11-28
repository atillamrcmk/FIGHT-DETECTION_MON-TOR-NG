"""EXP-001 kare özelliklerinden ayrışma, korelasyon ve gürültü ölçümü. Canlı motor değişmez."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from research.experiments.exp001_baseline.evaluate import dump_json
from research.experiments.exp001_baseline.metrics import roc_auc
from research.experiments.exp002_threshold.search import load_split
from research.experiments.exp003_classical.train import video_features


def _matrix(frame_dir: Path, rows: list[dict]) -> tuple[list[str], np.ndarray]:
    items = [video_features(frame_dir, row["sample_id"]) for row in rows]
    names = list(items[0])
    values = np.array([[item[name] for name in names] for item in items], dtype=float)
    return names, values


def _auc(rows: list[dict], column: np.ndarray) -> float | None:
    labels = [1 if row["label"] == "VIOLENT" else 0 for row in rows]
    return roc_auc(labels, list(column))


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    out = root / "research" / "results" / "FEATURE-ANALYSIS"
    out.mkdir(parents=True, exist_ok=True)
    frame_dir = source / "frame_metrics"
    train_rows = load_split(source / "train_predictions.csv")
    val_rows = load_split(source / "validation_predictions.csv")
    names, train_x = _matrix(frame_dir, train_rows)
    _names, val_x = _matrix(frame_dir, val_rows)
    correlation = np.corrcoef(train_x, rowvar=False)
    pairs = []
    for left in range(len(names)):
        for right in range(left + 1, len(names)):
            value = float(correlation[left, right])
            if abs(value) >= 0.85:
                pairs.append({"left": names[left], "right": names[right], "pearson_train": value})
    rng = np.random.default_rng(42)
    noise_rows = []
    for index, name in enumerate(names):
        scale = float(np.std(train_x[:, index]))
        noisy = val_x[:, index] + rng.normal(0.0, 0.1 * scale if scale > 0 else 0.0, size=len(val_rows))
        noise_rows.append(
            {
                "feature": name,
                "train_roc_auc": _auc(train_rows, train_x[:, index]),
                "validation_roc_auc": _auc(val_rows, val_x[:, index]),
                "validation_roc_auc_after_10pct_std_noise": _auc(val_rows, noisy),
                "train_missing_rate": float(np.isnan(train_x[:, index]).mean()),
                "train_mean": float(np.mean(train_x[:, index])),
                "train_std": scale,
            }
        )
    camera = {}
    for row, vector in zip(val_rows, val_x):
        key = f"{row['camera_id']}:{row['label']}"
        camera.setdefault(key, []).append(vector)
    camera_means = {
        key: {name: float(np.mean(np.stack(vectors)[:, index])) for index, name in enumerate(names)}
        for key, vectors in camera.items()
    }
    payload = {
        "features": noise_rows,
        "high_correlation_pairs_abs_at_least_0_85": pairs,
        "validation_camera_label_means": camera_means,
        "note": "Korelasyon eğitim kümesindedir. Gürültü, doğrulama değerlerine eğitim standart sapmasının yüzde 10'u eklenerek ölçülmüştür. Kimlik profili üretilmedi.",
    }
    dump_json(out / "feature_report.json", payload)
    phase = root / "research" / "phase_05"
    phase.mkdir(parents=True, exist_ok=True)
    ordered = sorted(noise_rows, key=lambda item: item["validation_roc_auc"] or 0, reverse=True)
    lines = [
        "# Özellik ayrışması",
        "",
        "Skorlar EXP-001 kare kayıtlarından video düzeyinde yeniden hesaplandı. Pose yeniden çalıştırılmadı. Test kümesi okunmadı.",
        "",
        "| Özellik | Eğitim ROC-AUC | Doğrulama ROC-AUC | Gürültü sonrası doğrulama ROC-AUC |",
        "| --- | ---: | ---: | ---: |",
    ]
    for item in ordered:
        lines.append(
            f"| {item['feature']} | {_fmt(item['train_roc_auc'])} | {_fmt(item['validation_roc_auc'])} | {_fmt(item['validation_roc_auc_after_10pct_std_noise'])} |"
        )
    lines.extend(["", "## Yüksek korelasyon (eğitim, |r| >= 0.85)", ""])
    if not pairs:
        lines.append("Bu eşiğin üstünde çift yok.")
    for pair in pairs:
        lines.append(f"- {pair['left']} ve {pair['right']}: {pair['pearson_train']:.3f}")
    lines.extend(
        [
            "",
            "Eksik değer oranı, bileşen sözlüğü olan karelerde sıfırdır; sözlük yoksa video özelliği 0 yazılır ve bu 0 eksik değer sayılmaz.",
            "Kamera ortalamaları `feature_report.json` içindedir. Kişi kimliği eşleştirilmedi.",
        ]
    )
    (phase / "FEATURE_ANALYSIS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("feature analysis", len(ordered), "pairs", len(pairs))


def _fmt(value: float | None) -> str:
    return "yok" if value is None else f"{value:.3f}"


if __name__ == "__main__":
    main()
