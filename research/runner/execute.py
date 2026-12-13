"""Konfigürasyon tabanlı CCTV araştırma yürütücüsü.

Eğitim başlatmaz. Kilitli test skoru üretmez. Özellik önbelleğini yeniden yazmaz.
"""

from __future__ import annotations

import json
from pathlib import Path

from research.datasets.vid_protocol_v2 import PROTOCOL_ID, development_manifest_rows
from research.evaluation.cctv_metrics import PRIMARY_METRIC, SECONDARY_METRICS, evaluate_record
from research.evaluation.locks import (
    assert_no_sealed_scoring,
    assert_trainable_rows,
    content_group_conflicts,
    frozen_split_ids,
    load_json,
    sha256_bytes,
)


TASKS = (
    "validate-dataset",
    "train",
    "evaluate",
    "cache-features",
    "benchmark",
    "metrics",
    "report",
    "evaluate-long-video",
)


def load_task_config(path: Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Araştırma konfigürasyonu bir nesne olmalıdır.")
    if "task" in data and data["task"] not in TASKS:
        raise ValueError(f"Bilinmeyen görev: {data['task']}")
    return data


def _root_from(config: dict, root: Path) -> Path:
    return Path(root)


def validate_dataset(config: dict, root: Path) -> dict:
    protocol_path = root / config["protocol_path"]
    protocol = load_json(protocol_path)
    if protocol["protocol_id"] != PROTOCOL_ID:
        raise RuntimeError("VID protokol kimliği v2 değil.")
    if protocol.get("scoring_sealed_test") or protocol.get("training_allowed_on_sealed_test"):
        raise RuntimeError("Protokol kilitli testi açıyor.")
    sealed = frozen_split_ids(root, protocol)
    if len(sealed) != int(protocol["sealed_test_count"]):
        raise RuntimeError("Kilitli VID sayısı protokolle uyuşmuyor.")
    quarantine_ids = {item["sample_id"] for item in protocol["quarantine"]}
    trainable_ids = set(protocol["trainable_ids"])
    if quarantine_ids & trainable_ids or quarantine_ids & sealed or trainable_ids & sealed:
        raise RuntimeError("VID v2 kümeleri kesişiyor.")
    manifest_rows = development_manifest_rows(root, protocol)
    written = (root / config["development_manifest_path"]).read_text(encoding="utf-8").splitlines()
    if len(written) != len(manifest_rows):
        raise RuntimeError("Geliştirme manifesti protokolden sapmış.")
    for row in manifest_rows:
        if row["sample_id"] in sealed:
            raise RuntimeError("Geliştirme manifestine kilitli VID kimliği girmiş.")
    conflicts = content_group_conflicts(manifest_rows)
    if conflicts:
        raise RuntimeError("Aynı içerik grubunda birden fazla eğitilebilir örnek var.")
    for group in protocol["duplicate_groups"]:
        if not group["crosses_sealed_split"]:
            continue
        if set(group["sample_ids"]) & trainable_ids:
            raise RuntimeError("Kilitli testi kesen bayt grubu eğitilebilir listede.")
    sample = [row for row in manifest_rows if row["trainable"]][:1]
    assert_trainable_rows(sample, sealed_ids=sealed, quarantine_ids=quarantine_ids, trainable_ids=trainable_ids)
    return {
        "status": "valid",
        "protocol_id": protocol["protocol_id"],
        "trainable_count": len(trainable_ids),
        "quarantine_count": len(quarantine_ids),
        "sealed_test_count": len(sealed),
        "sealed_scored": False,
        "frozen_split_sha256": protocol["frozen_split_sha256"],
    }


def train(config: dict, root: Path) -> dict:
    if config.get("allow_sealed_scoring") is True:
        raise RuntimeError("Kilitli test skoruna göre eğitim başlatılmaz.")
    protocol = load_json(root / config["protocol_path"])
    sealed = frozen_split_ids(root, protocol)
    rows = config.get("rows") or []
    if rows:
        assert_trainable_rows(
            rows,
            sealed_ids=sealed,
            quarantine_ids={item["sample_id"] for item in protocol["quarantine"]},
            trainable_ids=set(protocol["trainable_ids"]),
        )
    if not config.get("allow_training"):
        return {"status": "blocked", "started": False, "reason": "Bu düzenleme aşamasında eğitim kapalıdır."}
    if config.get("experiment_id") != "CCTV-01":
        raise RuntimeError("Eğitim yolu yalnızca CCTV-01 konfigürasyonu için açıktır.")
    from research.runner.cctv01 import run_cctv01

    result = run_cctv01(config, root)
    result["status"] = "completed"
    result["started"] = True
    return result


def evaluate(config: dict, root: Path) -> dict:
    assert_no_sealed_scoring(config)
    if not config.get("labels"):
        return {
            "status": "ready",
            "scored": False,
            "primary_metric": PRIMARY_METRIC,
            "reason": "Skor üretmek için etiket ve tahmin verilmedi. Kilitli test açılmadı.",
        }
    return {
        "status": "scored_development_only",
        "scored": True,
        "metrics": evaluate_record(
            labels=list(config["labels"]),
            predictions=list(config["predictions"]),
            scores=config.get("scores"),
            evaluation_unit=config.get("evaluation_unit", "short_clip"),
            analysis_seconds=config.get("analysis_seconds"),
            peak_vram_bytes=config.get("peak_vram_bytes"),
            peak_ram_bytes=config.get("peak_ram_bytes"),
            failed_analyses=config.get("failed_analyses"),
            attempted_analyses=config.get("attempted_analyses"),
            false_alarms=config.get("false_alarms"),
            observed_seconds=config.get("observed_seconds"),
            latency_seconds=config.get("latency_seconds"),
        ),
    }


def cache_features(config: dict, root: Path) -> dict:
    recipes = load_json(root / config["recipes_path"])
    return {"status": "not_rebuilt", "deleted": False, "recipes": recipes}


def benchmark(config: dict, root: Path) -> dict:
    spec = load_json(root / config["benchmark_path"])
    if spec.get("primary_metric") != PRIMARY_METRIC:
        raise RuntimeError("Birincil metrik balanced_accuracy olmalıdır.")
    if spec.get("derive_false_alarms_per_hour_from_short_clips"):
        raise RuntimeError("Kısa kliplerden saat başına yanlış alarm türetilmez.")
    missing = [name for name in SECONDARY_METRICS if name not in spec.get("secondary_metrics", [])]
    if missing:
        raise RuntimeError("Eksik ikincil metrikler: " + ", ".join(missing))
    return {"status": "protocol_ready", "primary_metric": spec["primary_metric"], "models_trained": False}


def metrics(config: dict, root: Path) -> dict:
    return evaluate(config, root)


def report(config: dict, root: Path) -> dict:
    payload = {
        "task": "report",
        "dataset_validation": validate_dataset(config, root) if config.get("protocol_path") else None,
        "benchmark": benchmark(config, root) if config.get("benchmark_path") else None,
        "sealed_tests_opened": False,
        "models_trained": False,
    }
    output = config.get("output_path")
    if output:
        target = root / output
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        payload["written"] = str(target)
    return payload


def evaluate_long_video(config: dict, root: Path) -> dict:
    """Uzun video kıyası. Ağır bağımlılıklar yalnızca bu görevde yüklenir."""
    assert_no_sealed_scoring(config)
    from research.long_video.protocol import run

    return run(config, root)


def run_task(task: str, config: dict, root: Path) -> dict:
    if task not in TASKS:
        raise ValueError(f"Bilinmeyen görev: {task}")
    handlers = {
        "validate-dataset": validate_dataset,
        "train": train,
        "evaluate": evaluate,
        "cache-features": cache_features,
        "benchmark": benchmark,
        "metrics": metrics,
        "report": report,
        "evaluate-long-video": evaluate_long_video,
    }
    result = handlers[task](config, _root_from(config, root))
    result["task"] = task
    return result


def frozen_hgb_sha256(root: Path) -> str:
    return sha256_bytes(root / "research" / "results" / "EXP-003-CLASSICAL" / "hist_gradient_boosting.joblib")
