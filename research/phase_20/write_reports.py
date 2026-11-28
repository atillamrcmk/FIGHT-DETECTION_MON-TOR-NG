"""Kaydedilmiş tek test geçişinden faz 20 raporlarını yazar. Videoyu yeniden açmaz."""

from __future__ import annotations

import csv
import json
import random
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from research.experiments.exp001_baseline.metrics import classification_metrics, pr_auc, roc_auc


METRICS = [
    "accuracy",
    "balanced_accuracy",
    "precision",
    "recall",
    "specificity",
    "f1",
    "macro_f1",
    "mcc",
    "roc_auc",
    "pr_auc",
    "false_positive_rate",
    "false_negative_rate",
]


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    source = root / "research" / "results" / "FINAL-TEST"
    rows = list(csv.DictReader((source / "predictions.csv").open(encoding="utf-8")))
    payload = json.loads((source / "method_metrics.json").read_text(encoding="utf-8"))
    completed = [row for row in rows if row["status"] == "COMPLETED" and row["baseline_prediction"]]
    intervals = {
        "seed": 42,
        "replicates": 1000,
        "unit": "incident_group",
        "groups": len({row["incident_group_id"] for row in completed}),
        "methods": {
            "baseline": _intervals(completed, "baseline_prediction", "max_risk_score"),
            "hist_gradient_boosting": _intervals(completed, "hgb_prediction", "hgb_score"),
            "majority_from_train": _intervals(completed, "majority_prediction", None),
        },
        "paired_hgb_minus_baseline": _paired(completed),
    }
    out = root / "research" / "phase_20"
    (out / "CONFIDENCE_INTERVALS.json").write_text(json.dumps(intervals, indent=2), encoding="utf-8")
    _csv(out / "BASELINE_VS_PROPOSED_MODEL.csv", payload, intervals)
    _figure(out / "FINAL_CONFUSION_MATRICES.png", payload)
    _results(out / "FINAL_TEST_RESULTS.md", payload, intervals)
    _append_development(out / "FINAL_TEST_RESULTS.md", root)
    _stats(out / "STATISTICAL_COMPARISON.md", payload, intervals)
    _limits(out / "LIMITATIONS.md")
    _summary(out / "PHASE_20_SUMMARY_TR.md", payload, intervals)
    print("phase20 reports", payload["methods"]["hist_gradient_boosting"]["balanced_accuracy"])


def _score_metrics(items: list[dict], prediction_key: str, score_key: str | None) -> dict:
    labels = [item["label"] for item in items]
    predictions = [item[prediction_key] for item in items]
    metrics = classification_metrics(labels, predictions)
    if score_key is None:
        metrics["roc_auc"] = None
        metrics["pr_auc"] = None
        return metrics
    scores = [float(item[score_key]) for item in items]
    binary = [1 if label == "VIOLENT" else 0 for label in labels]
    metrics["roc_auc"] = roc_auc(binary, scores)
    metrics["pr_auc"] = pr_auc(binary, scores)
    return metrics


def _intervals(rows: list[dict], prediction_key: str, score_key: str | None) -> dict:
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        grouped.setdefault(row["incident_group_id"], []).append(row)
    keys = sorted(grouped)
    rng = random.Random(42)
    buckets = {name: [] for name in METRICS}
    for _ in range(1000):
        sample = [item for key in (rng.choice(keys) for _key in keys) for item in grouped[key]]
        metrics = _score_metrics(sample, prediction_key, score_key)
        for name in METRICS:
            if metrics[name] is not None:
                buckets[name].append(float(metrics[name]))
    return {name: {"low": _percentile(values, 0.025), "high": _percentile(values, 0.975), "defined_replicates": len(values)} for name, values in buckets.items()}


def _paired(rows: list[dict]) -> dict:
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        grouped.setdefault(row["incident_group_id"], []).append(row)
    keys = sorted(grouped)
    rng = random.Random(42)
    buckets = {name: [] for name in METRICS}
    for _ in range(1000):
        sample = [item for key in (rng.choice(keys) for _key in keys) for item in grouped[key]]
        proposed = _score_metrics(sample, "hgb_prediction", "hgb_score")
        baseline = _score_metrics(sample, "baseline_prediction", "max_risk_score")
        for name in METRICS:
            if proposed[name] is None or baseline[name] is None:
                continue
            buckets[name].append(float(proposed[name]) - float(baseline[name]))
    return {name: {"low": _percentile(values, 0.025), "high": _percentile(values, 0.975), "defined_replicates": len(values)} for name, values in buckets.items()}


def _percentile(values: list[float], p: float):
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * p
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def _fmt(value) -> str:
    if value is None:
        return ""
    return f"{float(value):.6f}"


def _csv(path: Path, payload: dict, intervals: dict) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "metric",
                "baseline",
                "hist_gradient_boosting",
                "majority_from_train",
                "difference_hgb_minus_baseline",
                "difference_ci95_low",
                "difference_ci95_high",
            ],
        )
        writer.writeheader()
        for name in METRICS:
            base = payload["methods"]["baseline"].get(name)
            proposed = payload["methods"]["hist_gradient_boosting"].get(name)
            majority = payload["methods"]["majority_from_train"].get(name)
            paired = intervals["paired_hgb_minus_baseline"][name]
            writer.writerow(
                {
                    "metric": name,
                    "baseline": _fmt(base),
                    "hist_gradient_boosting": _fmt(proposed),
                    "majority_from_train": _fmt(majority),
                    "difference_hgb_minus_baseline": "" if base is None or proposed is None else _fmt(proposed - base),
                    "difference_ci95_low": _fmt(paired["low"]),
                    "difference_ci95_high": _fmt(paired["high"]),
                }
            )


def _figure(path: Path, payload: dict) -> None:
    figure, axes = plt.subplots(1, 3, figsize=(12.6, 4.2))
    titles = {
        "baseline": "EXP-001 baseline",
        "hist_gradient_boosting": "HistGradientBoosting",
        "majority_from_train": "Çoğunluk sınıfı",
    }
    for axis, key in zip(axes, titles):
        metrics = payload["methods"][key]
        matrix = np.array([[metrics["tn"], metrics["fp"]], [metrics["fn"], metrics["tp"]]])
        axis.imshow(matrix, cmap="Blues")
        axis.set_xticks([0, 1], ["NON_VIOLENT", "VIOLENT"], fontsize=8)
        axis.set_yticks([0, 1], ["NON_VIOLENT", "VIOLENT"], fontsize=8)
        axis.set_xlabel("Tahmin")
        axis.set_ylabel("Video etiketi")
        axis.set_title(titles[key], fontsize=10)
        for row in range(2):
            for col in range(2):
                axis.text(col, row, str(int(matrix[row, col])), ha="center", va="center")
    figure.tight_layout()
    figure.savefig(path, dpi=160)
    plt.close(figure)


def _line(metrics: dict, name: str) -> str:
    return (
        f"| {name} | {_fmt(metrics.get('f1'))} | {_fmt(metrics.get('precision'))} | {_fmt(metrics.get('recall'))} | "
        f"{_fmt(metrics.get('balanced_accuracy'))} | {_fmt(metrics.get('mcc'))} | {_fmt(metrics.get('roc_auc'))} | {_fmt(metrics.get('pr_auc'))} |"
    )


def _results(path: Path, payload: dict, intervals: dict) -> None:
    lines = [
        "# Nihai test",
        "",
        "Tek geçiş. Model ve eşik testten sonra değiştirilmedi. Başka aday skorlanmadı.",
        "",
        f"Video {payload['test_videos']}, olay grubu {payload['test_groups']}, başarısız {payload['failed']}, başarısız oran {payload['failed_rate']:.3f}.",
        f"Boru hattı ortalama FPS {payload['pipeline_mean_fps']}. Hist gradient boosting özellik ve tahmin süresi {payload['hgb_feature_and_predict_seconds']:.3f} saniye.",
        f"Çoğunluk sınıfı eğitim etiketlerinden geldi: {payload['majority_class_from_train']}.",
        "",
        "| Yöntem | F1 | Precision | Recall | Balanced accuracy | MCC | ROC-AUC | PR-AUC |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for key, title in (
        ("baseline", "Baseline"),
        ("hist_gradient_boosting", "Hist gradient boosting"),
        ("majority_from_train", "Çoğunluk"),
    ):
        lines.append(_line(payload["methods"][key], title))
    lines.extend(["", "## Karmaşıklık matrisleri", ""])
    for key, title in (
        ("baseline", "Baseline"),
        ("hist_gradient_boosting", "Hist gradient boosting"),
        ("majority_from_train", "Çoğunluk"),
    ):
        metrics = payload["methods"][key]
        lines.append(
            f"- {title}: TP {metrics['tp']}, FP {metrics['fp']}, TN {metrics['tn']}, FN {metrics['fn']}, "
            f"accuracy {_fmt(metrics['accuracy'])}, specificity {_fmt(metrics['specificity'])}, "
            f"FPR {_fmt(metrics['false_positive_rate'])}, FNR {_fmt(metrics['false_negative_rate'])}, macro F1 {_fmt(metrics['macro_f1'])}."
        )
    lines.extend(["", "## Grup bootstrap %95", ""])
    for method, table in intervals["methods"].items():
        band = table["balanced_accuracy"]
        lines.append(f"- {method} balanced accuracy: {_fmt(band['low'])} – {_fmt(band['high'])}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _append_development(path: Path, root: Path) -> None:
    import joblib

    from research.experiments.exp002_threshold.search import load_split
    from research.experiments.exp003_classical.train import video_features

    source = root / "research" / "results" / "EXP-001-FROZEN-BASELINE"
    model = joblib.load(root / "research" / "results" / "EXP-003-CLASSICAL" / "hist_gradient_boosting.joblib")
    classical = json.loads((root / "research" / "results" / "EXP-003-CLASSICAL" / "classical_results.json").read_text(encoding="utf-8"))
    record = next(item for item in classical["models"] if item["name"] == "hist_gradient_boosting")
    names = classical["features"]
    train_rows = load_split(source / "train_predictions.csv")
    matrix = np.array(
        [[video_features(source / "frame_metrics", row["sample_id"])[name] for name in names] for row in train_rows],
        dtype=float,
    )
    labels = [row["label"] for row in train_rows]
    predictions = ["VIOLENT" if item == 1 else "NON_VIOLENT" for item in model.predict(matrix)]
    scores = list(model.predict_proba(matrix)[:, 1])
    train = classification_metrics(labels, predictions)
    binary = [1 if label == "VIOLENT" else 0 for label in labels]
    train["roc_auc"] = roc_auc(binary, scores)
    train["pr_auc"] = pr_auc(binary, scores)
    folds = [fold["balanced_accuracy"] for fold in record["validation"]["group_kfold_train"]]
    validation = record["validation"]
    text = path.read_text(encoding="utf-8")
    text += (
        "\n## Eğitim, çapraz doğrulama ve doğrulama\n\n"
        "Eğitim satırı, tüm eğitim verisine sığmış modelin aynı verilere tekrar bakmasıdır. İyimserdir.\n\n"
        f"GroupKFold balanced accuracy: {', '.join(_fmt(value) for value in folds)}. Ortalama {_fmt(sum(folds) / len(folds))}.\n\n"
        "| Katman | F1 | Balanced accuracy | Precision | Recall | MCC | ROC-AUC |\n"
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |\n"
        f"| Eğitim, örnek içi | {_fmt(train['f1'])} | {_fmt(train['balanced_accuracy'])} | {_fmt(train['precision'])} | {_fmt(train['recall'])} | {_fmt(train['mcc'])} | {_fmt(train['roc_auc'])} |\n"
        f"| Doğrulama | {_fmt(validation['f1'])} | {_fmt(validation['balanced_accuracy'])} | {_fmt(validation['precision'])} | {_fmt(validation['recall'])} | {_fmt(validation['mcc'])} | {_fmt(validation['roc_auc'])} |\n"
    )
    path.write_text(text, encoding="utf-8")


def _stats(path: Path, payload: dict, intervals: dict) -> None:
    lines = [
        "# İstatistik",
        "",
        "Birim olay grubudur. 1000 tekrar, tohum 42, yüzdelik aralık. Aynı çekiliş baseline ve aday için ortaktır.",
        "",
        "| Metrik | Fark | Alt | Üst |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name in METRICS:
        paired = intervals["paired_hgb_minus_baseline"][name]
        base = payload["methods"]["baseline"].get(name)
        proposed = payload["methods"]["hist_gradient_boosting"].get(name)
        diff = None if base is None or proposed is None else proposed - base
        lines.append(f"| {name} | {_fmt(diff)} | {_fmt(paired['low'])} | {_fmt(paired['high'])} |")
    lines.extend(
        [
            "",
            "Aralık sıfırı içeriyorsa bu test kümesinde farkın yönü gürültüden ayrılamaz.",
            "Çoğunluk sınıfının ROC-AUC ve PR-AUC değerleri yoktur. Sabit skor sıralama yapmaz.",
            "Bu aralıklar cezaevi kamerasına genellenmez.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _limits(path: Path) -> None:
    path.write_text(
        """# Sınırlar

Nihai test, kontrollü AIRTLab kliplerindeki video düzeyi sınıflandırmayı ölçer. Cezaevi koşullarında doğrulama veya üretim onayı değildir.

Aktör kimliği metadata’da yoktur. Aynı oyuncuların bölmeler arasında tekrar etmesi ölçülemedi. SHA-256 kopya bulunmadı. Bu, sahne benzerliğini elemez.

Zamansal ground truth yoktur. Olayın başlangıcı ve çok kameralı senkronizasyon bu testin konusu değildir.

Model, doğrulama balanced accuracy ile üç klasik aday arasından seçildi. Bu seçim testten önce yapıldı ve testten sonra değiştirilmedi. Doğrulama noktası, grup çapraz doğrulama ortalamasından yüksektir.

`person_count_mean` ve `clustering_score_mean` permütasyon skorlarını yükseltir. Birbirleriyle ve sahne düzeniyle ilişkili olabilirler. Önem sırası nedensel bir açıklama değildir.

`fight_model_score` sabit sıfırdır. Öğrenilmiş bir ölçekleyici yoktur. Karar eşiği 0.5’tir ve testte aranmadı.

Altı modelin 0.809 tanı ortalaması seçimi değiştirmedi. Testte yalnızca baseline, dondurulmuş aday ve eğitim çoğunluğu değerlendirildi.
""",
        encoding="utf-8",
    )


def _summary(path: Path, payload: dict, intervals: dict) -> None:
    proposed = payload["methods"]["hist_gradient_boosting"]
    baseline = payload["methods"]["baseline"]
    majority = payload["methods"]["majority_from_train"]
    band = intervals["paired_hgb_minus_baseline"]["balanced_accuracy"]
    f1_band = intervals["paired_hgb_minus_baseline"]["f1"]
    pr_band = intervals["paired_hgb_minus_baseline"]["pr_auc"]
    path.write_text(
        f"""# Faz 20 özeti

Denetimde grup kesişimi ve test önbelleği bulunmadı. Dondurulmuş model, yayımlanan doğrulama metriklerini yeniden üretti. Test bir kez açıldı. Model dosyası değişmedi.

Eğitim içi GroupKFold balanced accuracy ortalaması 0.726580’dir. Doğrulama F1 0.857143, balanced accuracy 0.798913, MCC 0.592220, ROC-AUC 0.865036. Bu sayılar test sonucu değildir.

Test, 70 video ve 35 grup. Başarısız analiz 0. Boru hattı ortalama FPS {payload['pipeline_mean_fps']:.2f}.

| Yöntem | F1 | Balanced accuracy | Precision | Recall | MCC | ROC-AUC | PR-AUC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | {_fmt(baseline['f1'])} | {_fmt(baseline['balanced_accuracy'])} | {_fmt(baseline['precision'])} | {_fmt(baseline['recall'])} | {_fmt(baseline['mcc'])} | {_fmt(baseline['roc_auc'])} | {_fmt(baseline['pr_auc'])} |
| Hist gradient boosting | {_fmt(proposed['f1'])} | {_fmt(proposed['balanced_accuracy'])} | {_fmt(proposed['precision'])} | {_fmt(proposed['recall'])} | {_fmt(proposed['mcc'])} | {_fmt(proposed['roc_auc'])} | {_fmt(proposed['pr_auc'])} |
| Çoğunluk | {_fmt(majority['f1'])} | {_fmt(majority['balanced_accuracy'])} | {_fmt(majority['precision'])} | {_fmt(majority['recall'])} | {_fmt(majority['mcc'])} |  |  |

Adayın test F1 değeri çoğunluk F1 değerinin üstündedir. Balanced accuracy ve MCC de çoğunluğun 0.500 ve tanımsız değerlerinden yüksektir. Başarı yalnız F1 ile okunmaz.

Baseline’a göre balanced accuracy farkının %95 grup aralığı {_fmt(band['low'])} – {_fmt(band['high'])}. F1 farkının aralığı {_fmt(f1_band['low'])} – {_fmt(f1_band['high'])}. PR-AUC farkının aralığı {_fmt(pr_band['low'])} – {_fmt(pr_band['high'])}.

Doğrulama balanced accuracy 0.799’dan testteki {_fmt(proposed['balanced_accuracy'])} değerine inmiştir. Test PR-AUC, baseline PR-AUC değerinin altındadır. Bu düşüşler gizlenmez.

Ayrıntı `FINAL_TEST_RESULTS.md` ve `STATISTICAL_COMPARISON.md` dosyalarındadır. Bu sonuç AIRTLab video sınıflandırmasıdır. Cezaevi doğrulaması veya üretim onayı değildir.
""",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
