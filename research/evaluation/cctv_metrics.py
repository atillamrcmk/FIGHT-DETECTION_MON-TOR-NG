"""Ortak CCTV değerlendirme metrikleri.

Birincil metrik dengeli doğruluktur. Saat başına yanlış alarm ve tespit
gecikmesi yalnızca uzun, referans etiketli videoda raporlanır. Kısa
kliplerden saha yanlış alarm oranı türetilmez.
"""

from __future__ import annotations

from research.experiments.exp001_baseline.metrics import classification_metrics, pr_auc, roc_auc


PRIMARY_METRIC = "balanced_accuracy"
SECONDARY_METRICS = (
    "f1",
    "recall",
    "precision",
    "specificity",
    "mcc",
    "roc_auc",
    "pr_auc",
    "seconds_per_video",
    "peak_vram_bytes",
    "peak_ram_bytes",
    "analysis_failure_rate",
)
LONG_REFERENCE_METRICS = ("false_alarms_per_hour", "detection_latency_seconds")


def score_predictions(
    labels: list[str],
    predictions: list[str],
    scores: list[float] | None = None,
    *,
    positive: str = "VIOLENT",
) -> dict:
    metrics = classification_metrics(labels, predictions, positive)
    if scores is None:
        metrics["roc_auc"] = None
        metrics["pr_auc"] = None
        return metrics
    binary = []
    used_scores = []
    for label, score in zip(labels, scores):
        if label not in {positive, "NON_VIOLENT"} or score is None:
            continue
        binary.append(1 if label == positive else 0)
        used_scores.append(float(score))
    metrics["roc_auc"] = roc_auc(binary, used_scores)
    metrics["pr_auc"] = pr_auc(binary, used_scores)
    return metrics


def resource_metrics(
    *,
    video_count: int,
    analysis_seconds: float | None = None,
    peak_vram_bytes: int | None = None,
    peak_ram_bytes: int | None = None,
    failed_analyses: int | None = None,
    attempted_analyses: int | None = None,
) -> dict:
    seconds_per_video = None
    if analysis_seconds is not None and video_count > 0:
        seconds_per_video = float(analysis_seconds) / int(video_count)
    failure_rate = None
    if failed_analyses is not None and attempted_analyses:
        failure_rate = float(failed_analyses) / float(attempted_analyses)
    return {
        "video_count": int(video_count),
        "analysis_seconds": analysis_seconds,
        "seconds_per_video": seconds_per_video,
        "peak_vram_bytes": peak_vram_bytes,
        "peak_ram_bytes": peak_ram_bytes,
        "failed_analyses": failed_analyses,
        "attempted_analyses": attempted_analyses,
        "analysis_failure_rate": failure_rate,
    }


def false_alarms_per_hour(
    *,
    evaluation_unit: str,
    false_alarms: int | None = None,
    observed_seconds: float | None = None,
) -> dict:
    """Kısa klip sayısından saat başına oran üretmez."""
    if evaluation_unit != "long_reference_video":
        return {
            "value": None,
            "reported": False,
            "reason": "Kısa video kliplerinden saat başına gerçek saha yanlış alarm oranı türetilmez.",
        }
    if false_alarms is None or observed_seconds is None or observed_seconds <= 0:
        return {
            "value": None,
            "reported": False,
            "reason": "Uzun referans video için yanlış alarm sayısı ve gözlem süresi birlikte verilmedi.",
        }
    return {
        "value": float(false_alarms) * 3600.0 / float(observed_seconds),
        "reported": True,
        "reason": "Değer, referans etiketli uzun videonun kendi gözlem süresinden hesaplandı.",
    }


def detection_latency(
    *,
    evaluation_unit: str,
    latency_seconds: float | None = None,
) -> dict:
    if evaluation_unit != "long_reference_video":
        return {
            "value": None,
            "reported": False,
            "reason": "Tespit gecikmesi kısa kliplerden türetilmez. Olay zaman damgası olan uzun video gerekir.",
        }
    if latency_seconds is None:
        return {
            "value": None,
            "reported": False,
            "reason": "Uzun videoda ölçülmüş gecikme verilmedi.",
        }
    return {"value": float(latency_seconds), "reported": True, "reason": "Verilen uzun video ölçümü."}


def evaluate_record(
    *,
    labels: list[str],
    predictions: list[str],
    scores: list[float] | None = None,
    evaluation_unit: str = "short_clip",
    video_count: int | None = None,
    analysis_seconds: float | None = None,
    peak_vram_bytes: int | None = None,
    peak_ram_bytes: int | None = None,
    failed_analyses: int | None = None,
    attempted_analyses: int | None = None,
    false_alarms: int | None = None,
    observed_seconds: float | None = None,
    latency_seconds: float | None = None,
) -> dict:
    if evaluation_unit not in {"short_clip", "long_reference_video"}:
        raise ValueError("evaluation_unit short_clip veya long_reference_video olmalıdır.")
    classification = score_predictions(labels, predictions, scores)
    count = len(labels) if video_count is None else int(video_count)
    resources = resource_metrics(
        video_count=count,
        analysis_seconds=analysis_seconds,
        peak_vram_bytes=peak_vram_bytes,
        peak_ram_bytes=peak_ram_bytes,
        failed_analyses=failed_analyses,
        attempted_analyses=attempted_analyses,
    )
    return {
        "primary_metric": PRIMARY_METRIC,
        "primary_value": classification.get(PRIMARY_METRIC),
        "classification": classification,
        "resources": resources,
        "false_alarms_per_hour": false_alarms_per_hour(
            evaluation_unit=evaluation_unit,
            false_alarms=false_alarms,
            observed_seconds=observed_seconds,
        ),
        "detection_latency_seconds": detection_latency(
            evaluation_unit=evaluation_unit,
            latency_seconds=latency_seconds,
        ),
        "evaluation_unit": evaluation_unit,
        "protocol_note": "Farklı deney protokollerindeki skorlar aynı ölçüm değildir ve doğrudan sıralanmaz.",
    }
