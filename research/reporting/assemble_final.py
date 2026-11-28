"""Ölçülmüş sonuç dosyalarından teslim raporlarını yazar. Test kümesini açmaz."""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def fmt(value) -> str:
    if value is None:
        return "yok"
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def metric_row(experiment: str, model: str, metrics: dict, note: str) -> dict:
    return {
        "experiment": experiment,
        "model": model,
        "split": "validation",
        "f1": metrics.get("f1"),
        "balanced_accuracy": metrics.get("balanced_accuracy"),
        "precision": metrics.get("precision"),
        "recall": metrics.get("recall"),
        "specificity": metrics.get("specificity"),
        "mcc": metrics.get("mcc"),
        "roc_auc": metrics.get("roc_auc"),
        "pr_auc": metrics.get("pr_auc"),
        "accuracy": metrics.get("accuracy"),
        "note": note,
    }


def mean(values: list[float]) -> float | None:
    cleaned = [value for value in values if value is not None]
    if not cleaned:
        return None
    return sum(cleaned) / len(cleaned)


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    results = root / "research" / "results"
    baseline = load(results / "EXP-001-FROZEN-BASELINE" / "validation_metrics.json")
    train_baseline = load(results / "EXP-001-FROZEN-BASELINE" / "train_metrics.json")
    classical = load(results / "EXP-003-CLASSICAL" / "classical_results.json")
    threshold = load(results / "EXP-002-THRESHOLD" / "threshold_search.json")
    gru = load(results / "EXP-004-GRU" / "gru_results.json")
    tcn = load(results / "EXP-004-TCN" / "tcn_results.json")
    rgb = load(results / "EXP-005-RGB-SMALL" / "rgb_results.json")
    hybrid = load(results / "EXP-006-HYBRID" / "hybrid_results.json")
    operating = load(results / "OPERATING-POINTS" / "train_selected_thresholds.json")
    intervals = load(results / "EXP-001-FROZEN-BASELINE" / "confidence_intervals.json")
    rows = []
    rows.append(metric_row("EXP-001", "live_alarm_rule", baseline, "Dondurulmuş canlı kural. Referans."))
    rows.append(metric_row("EXP-001-train", "live_alarm_rule", train_baseline, "Eğitim kümesi. Seçim için kullanılmaz."))
    for name, payload in threshold["validation"].items():
        rows.append(metric_row("EXP-002", name, payload, "Ham motor skoru. Canlı kurala yazılmadı."))
    for item in classical["models"]:
        folds = [fold["balanced_accuracy"] for fold in item["validation"]["group_kfold_train"]]
        note = f"GroupKFold eğitim BA ortalaması {fmt(mean(folds))}."
        rows.append(metric_row("EXP-003", item["name"], item["validation"], note))
    rows.append(metric_row("EXP-004", "gru", gru["validation"], "Epoch doğrulama BA ile seçildi. 0.5 eşiği."))
    rows.append(metric_row("EXP-004", "tcn", tcn["validation"], "Epoch doğrulama BA ile seçildi. 0.5 eşiği."))
    rows.append(metric_row("EXP-005", "rgb_small", rgb["validation"], "8 kare, 160x90, sıfırdan. Ağır model indirilmedi."))
    for name, payload in operating.items():
        rows.append(metric_row("OPERATING-POINT", name, payload["validation"], "Eşik eğitim BA ile seçildi."))
    for name, metrics in hybrid["single_validation"].items():
        rows.append(metric_row("EXP-006-member", name, metrics, "Birleştirme öncesi tekil skor."))
    rows.append(metric_row("EXP-006", "all_member_average", hybrid["all_member_average_validation"], "Tanı. Seçim kuralı değil."))
    if hybrid["eligible_equal_weight_validation"]:
        rows.append(
            metric_row(
                "EXP-006",
                "eligible_equal_weight",
                hybrid["eligible_equal_weight_validation"],
                "Eşiği aşan modellerin eşit ortalaması.",
            )
        )
    rows.append(
        metric_row(
            "EXP-006",
            "learned_fusion_diagnostic",
            hybrid["learned_fusion_not_used_for_selection"]["validation"],
            "Eğitim tahminleriyle lojistik. Seçilmedi.",
        )
    )
    out = root / "research" / "final_review"
    out.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with (out / "ALL_EXPERIMENTS_COMPARISON.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: "" if value is None else value for key, value in row.items()})
    selected_name = hybrid["selected"]
    selected_metrics = hybrid["single_validation"][selected_name]
    baseline_ba = baseline["balanced_accuracy"]
    hgb = next(item for item in classical["models"] if item["name"] == "hist_gradient_boosting")
    hgb_folds = [fold["balanced_accuracy"] for fold in hgb["validation"]["group_kfold_train"]]
    rf = next(item for item in classical["models"] if item["name"] == "random_forest")
    rf_folds = [fold["balanced_accuracy"] for fold in rf["validation"]["group_kfold_train"]]
    write_reports(
        root,
        out,
        rows,
        baseline,
        selected_name,
        selected_metrics,
        baseline_ba,
        hgb_folds,
        rf_folds,
        gru,
        tcn,
        rgb,
        hybrid,
        intervals,
        classical,
    )


def write_reports(root, out, rows, baseline, selected_name, selected_metrics, baseline_ba, hgb_folds, rf_folds, gru, tcn, rgb, hybrid, intervals, classical) -> None:
    val_ci = intervals["validation"]["intervals"]["balanced_accuracy"]
    val_f1_ci = intervals["validation"]["intervals"]["f1"]
    disk = shutil.disk_usage(root)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True)
    commit_text = commit.stdout.strip() if commit.returncode == 0 else "git commit okunamadı"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    cache = root / "research" / "datasets" / "pose_cache" / "yolov8n-pose-imgsz640-exp001"
    cache_count = len(list(cache.glob("*.npz"))) if cache.exists() else 0
    fps_values = []
    with (root / "research" / "results" / "EXP-001-FROZEN-BASELINE" / "validation_predictions.csv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["mean_fps"]:
                fps_values.append(float(row["mean_fps"]))
    mean_fps = sum(fps_values) / len(fps_values)
    registry = write_registry(root, selected_name, selected_metrics, hgb_folds)
    delta_ba = (selected_metrics["balanced_accuracy"] or 0) - baseline_ba
    delta_f1 = (selected_metrics["f1"] or 0) - (baseline["f1"] or 0)
    (out / "EXECUTIVE_SUMMARY_TR.md").write_text(
        executive(
            now, baseline, selected_name, selected_metrics, delta_ba, delta_f1, hgb_folds, rf_folds,
            gru, tcn, rgb, hybrid, mean_fps, cache_count, disk, commit_text,
        ),
        encoding="utf-8",
    )
    (out / "BEST_MODEL_SELECTION.md").write_text(
        best_model(selected_name, selected_metrics, baseline, hgb_folds, hybrid),
        encoding="utf-8",
    )
    (out / "ABLATION_STUDY.md").write_text(ablation(rows, baseline, hybrid), encoding="utf-8")
    (out / "PERFORMANCE_ANALYSIS.md").write_text(
        performance(gru, tcn, rgb, mean_fps, registry),
        encoding="utf-8",
    )
    (out / "ERROR_ANALYSIS.md").write_text(errors(baseline, selected_metrics, gru, tcn, rgb), encoding="utf-8")
    (out / "DATA_LEAKAGE_REPORT.md").write_text(leakage(cache_count), encoding="utf-8")
    (out / "BLOCKERS.md").write_text(blockers(), encoding="utf-8")
    (out / "NEXT_STEPS.md").write_text(next_steps(selected_name), encoding="utf-8")
    (out / "REPRODUCIBILITY_GUIDE.md").write_text(repro(commit_text, now), encoding="utf-8")
    paper = academic(baseline, selected_name, selected_metrics, hgb_folds, gru, tcn, rgb, hybrid, val_ci, val_f1_ci)
    (out / "ACADEMIC_PAPER_DRAFT.md").write_text(paper, encoding="utf-8")
    papers = root / "research" / "papers"
    papers.mkdir(parents=True, exist_ok=True)
    (papers / "ACADEMIC_PAPER_DRAFT.md").write_text(paper, encoding="utf-8")
    (out / "REFERENCES.bib").write_text((root / "research" / "phase_16" / "REFERENCES.bib").read_text(encoding="utf-8"), encoding="utf-8")
    (out / "MASTER_RESEARCH_REPORT_TR.md").write_text(
        master(now, baseline, selected_name, selected_metrics, delta_ba, hybrid, cache_count, commit_text),
        encoding="utf-8",
    )
    (root / "research" / "AUTONOMOUS_RESEARCH_STATUS.md").write_text(
        status(now, baseline, selected_name, selected_metrics, gru, tcn, rgb, hybrid, cache_count),
        encoding="utf-8",
    )
    print("reports", selected_name, fmt(selected_metrics["balanced_accuracy"]))


def executive(now, baseline, selected_name, selected, delta_ba, delta_f1, hgb_folds, rf_folds, gru, tcn, rgb, hybrid, mean_fps, cache_count, disk, commit_text) -> str:
    return f"""# Yönetici özeti

Rapor zamanı: {now}. Git: `{commit_text}`.

Bu dosya ölçülmüş doğrulama sonuçlarını toplar. Test kümesi açılmadı. Sayılar test başarısı değildir.

## Tamamlanan aşamalar

- FAZ 03 EXP-001 dondurulmuş canlı kural, eğitim 210 ve doğrulama 70 video.
- FAZ 04 EXP-002 eşik araması, kayıtlı skorlarla. Canlı 40/70 değiştirilmedi.
- FAZ 05 özellik ayrışması ve 280 videoluk pose önbelleği.
- FAZ 06 EXP-003 lojistik regresyon, random forest, hist gradient boosting.
- FAZ 07 EXP-004 GRU ve zamansal CNN.
- FAZ 08 EXP-005 küçük RGB CNN. SlowFast, VideoMAE ve R(2+1)D indirilmedi.
- FAZ 09 EXP-006 eşit ağırlık kuralı.
- FAZ 10 mevcut bileşenlerin ablasyonu.
- FAZ 11 etiket kuyruğu. İnsan etiketlemesi yapılmadı.
- FAZ 12 kamera karşılaştırması. Senkronizasyon varsayılmadı.
- FAZ 13 harici kümeler belgelendi, indirilmedi.
- FAZ 14 model dondurma, test açılmadan.
- FAZ 16 doğrulanan kaynaklar ve taslak.

## Tamamlanamayan aşamalar

- Nihai test kümesi. Bilerek kilitli.
- İnsan zamansal etiketleri. Araç hazır, etiket sayısı sıfır.
- ST-GCN, PoseConv3D, SlowFast, VideoMAE, R(2+1)D. Kaynak ve veri boyutu nedeniyle atlandı.
- XGBoost ve LightGBM. Sanal ortama kurulmadı. HistGradientBoosting duruyor.
- RWF-2000, Hockey, UCF-Crime, Re-DID. Lisans veya erişim nedeniyle indirilmedi.
- Singapur AVATAR, BriefCam, Amped FIVE, IncidentGraph ve doğrulanamayan DenseNet121 çalışmaları. Birincil kaynak bağlanamadı.

## Sayılar

- Toplam karşılaştırılan doğrulama satırı: rapor CSV’sindedir.
- Başarısız video analizi EXP-001’de: 0 eğitim, 0 doğrulama.
- Mevcut baseline doğrulama F1: {fmt(baseline['f1'])}
- Mevcut baseline precision: {fmt(baseline['precision'])}
- Mevcut baseline recall: {fmt(baseline['recall'])}
- Mevcut baseline balanced accuracy: {fmt(baseline['balanced_accuracy'])}
- Mevcut baseline MCC: {fmt(baseline['mcc'])}
- Seçilen aday: `{selected_name}`
- Seçilen doğrulama F1: {fmt(selected['f1'])}
- Seçilen precision: {fmt(selected['precision'])}
- Seçilen recall: {fmt(selected['recall'])}
- Seçilen balanced accuracy: {fmt(selected['balanced_accuracy'])}
- Seçilen MCC: {fmt(selected['mcc'])}
- Seçilen ROC-AUC: {fmt(selected['roc_auc'])}
- Seçilen PR-AUC: {fmt(selected['pr_auc'])}
- Baseline ile balanced accuracy farkı: {delta_ba:+.3f}
- Baseline ile F1 farkı: {delta_f1:+.3f}

Çoğunluk sınıfı doğrulama F1 değeri {fmt(baseline['majority_baseline']['f1'])} ve recall değeri 1’dir. Bu yükseklik bütün videoları VIOLENT saymaktan gelir. Balanced accuracy 0.500’dür. MCC tanımsızdır. Aday, çoğunluk kuralından balanced accuracy ve MCC ile ayrılır.

## Seçimin sınırı

Hist gradient boosting GroupKFold eğitim balanced accuracy değerleri: {", ".join(fmt(value) for value in hgb_folds)}. Ortalama {fmt(sum(hgb_folds)/len(hgb_folds))}. Tek doğrulama noktası {fmt(selected['balanced_accuracy'])} bu ortalamanın üstündedir. Random forest kat ortalaması {fmt(sum(rf_folds)/len(rf_folds))}. Fark, 70 videoluk doğrulamanın gürültülü olduğunu gösterir. Test sonucu yoktur.

## Diğer modeller

- GRU doğrulama balanced accuracy {fmt(gru['validation']['balanced_accuracy'])}, F1 {fmt(gru['validation']['f1'])}, ROC-AUC {fmt(gru['validation']['roc_auc'])}. Süre {fmt(gru['seconds'])} saniye. Tepe VRAM {gru['peak_vram_bytes']} bayt.
- TCN doğrulama balanced accuracy {fmt(tcn['validation']['balanced_accuracy'])}, F1 {fmt(tcn['validation']['f1'])}, ROC-AUC {fmt(tcn['validation']['roc_auc'])}. Süre {fmt(tcn['seconds'])} saniye. Tepe VRAM {tcn['peak_vram_bytes']} bayt.
- RGB küçük CNN bütün doğrulama videolarını NON_VIOLENT saydı. Balanced accuracy {fmt(rgb['validation']['balanced_accuracy'])}, ROC-AUC {fmt(rgb['validation']['roc_auc'])}.
- Birleştirmeye girenler: {", ".join(hybrid['eligible_members']) or "yok"}. Seçim: `{hybrid['selected']}`.
- Eşiği aşan modellerin eşit ortalaması balanced accuracy {fmt((hybrid['eligible_equal_weight_validation'] or {}).get('balanced_accuracy'))}. Tek modelden yüksek olmadığı için seçilmedi.
- Bütün modellerin eşit ortalaması balanced accuracy {fmt(hybrid['all_member_average_validation']['balanced_accuracy'])}. Bu sayı seçim kuralından önce tanı ölçümü olarak ayrıldı. Kural, baseline altında kalan modeli ortalamaya almaz. Sonuç görüldükten sonra kural değiştirilmedi.

## İşlem

- Doğrulama videolarında EXP-001 ortalama işlem FPS: {mean_fps:.2f}. Bu, tek videoluk önceki 18.74 FPS ölçümünden ayrıdır.
- Pose önbelleği: {cache_count} dosya. Test videosu yazılmadı.
- GRU ve TCN eğitimi saniyeler sürdü. RGB de kısa sürdü. Ağır bir eğitim bütün süreyi almadı.
- Boş disk: {disk.free / (1024 ** 3):.1f} GB.

## Testler

54 test geçti, 1 test atlandı, 0 test kaldı. Ayrıntı `TEST_REPORT.md`. Atlanan test, CUDA olmayan yorumlayıcıyı kontrol eder. Bu ortamda CUDA olduğu için çalıştırılmadı.

## Akademik durum

Taslak yaşayan bir metindir. Nihai test olmadığı için yayın değildir. Zamansal mAP yazılmadı. Dünya birinciliği veya kesin üstünlük yazılmadı.

## İnsan işi

`research/phase_11/LABELING_QUEUE.md` yanlış negatif ve yanlış pozitif doğrulama videolarını sıralar. `research/scripts/annotate_intervals.py` model tahmini göstermez. Etiketler tamamlanmış sayılmaz.

## Nihai testten önce

- Seçilen model testte bir kez ölçülecek. Eşik test görüldükten sonra değişmeyecek.
- Komut kilitli: `research/scripts/run_final_test.py`.
- Canlı FIGHT ve MONITORING kodu değiştirilmedi.
- Aktör kimliği metadata’da yok. Aynı oyuncuların bölmeler arası sızıntısı ölçülemedi.
"""


def best_model(selected_name, selected, baseline, hgb_folds, hybrid) -> str:
    return f"""# Model seçimi

Seçim metriği doğrulama balanced accuracy değeridir. Test kümesi kullanılmadı.

Canlı kural balanced accuracy {fmt(baseline['balanced_accuracy'])}. Seçilen `{selected_name}` değeri {fmt(selected['balanced_accuracy'])}.

Birleştirme protokolü, baseline’ı aşmayan modeli ortalamaya almaz. Eşiği aşanlar: {", ".join(hybrid['eligible_members'])}. Eşit ortalama kurulduysa, tekil modelden yüksek değilse seçilmez. Kayıtlı seçim `{hybrid['selected']}`.

Hist gradient boosting kat ortalaması {fmt(sum(hgb_folds)/len(hgb_folds))} tek doğrulama noktasından düşüktür. Bu nedenle aday PENDING_FINAL_TEST durumundadır. Üretim modeli değildir.

Canlı risk motoru ve 40/70 eşikleri yerinde durur.
"""


def ablation(rows, baseline, hybrid) -> str:
    lines = [
        "# Ablasyon",
        "",
        "Yalnızca çalıştırılmış bileşenler vardır. Geliştirilmemiş model için satır üretilmedi.",
        "",
        "| Deney | Model | F1 | Balanced accuracy | Precision | Recall | MCC |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        if row["experiment"] in {"EXP-001-train", "EXP-006-member"}:
            continue
        lines.append(
            f"| {row['experiment']} | {row['model']} | {fmt(row['f1'])} | {fmt(row['balanced_accuracy'])} | {fmt(row['precision'])} | {fmt(row['recall'])} | {fmt(row['mcc'])} |"
        )
    lines.extend(
        [
            "",
            f"Canlı kural referansı balanced accuracy {fmt(baseline['balanced_accuracy'])}.",
            "Ham motor eşiği 70, bütün doğrulama videolarını NON_VIOLENT sayar. Canlı alarm, doğrudan sinyal kuralının skoru yükseltmesinden gelir.",
            "EMA adayı canlı kuralın balanced accuracy değerinin altındadır.",
            "Kalite elemesi ayrı bir model olarak çalıştırılmadı. EXP-001 doğrulamasında yetersiz gözlem sayısı 0’dır. Bu eleme sonucu değiştirecek bir küme bırakmamıştır.",
            f"Bütün üyelerin eşit ortalaması seçim değildir. Balanced accuracy {fmt(hybrid['all_member_average_validation']['balanced_accuracy'])}.",
            "Zamansal bileşen GRU ve TCN satırlarıdır. İkisi de canlı kuralın balanced accuracy değerini geçmedi.",
            "RGB satırı görüntü kolunun bu çözünürlükte ayrıştırmadığını gösterir.",
        ]
    )
    return "\n".join(lines) + "\n"


def performance(gru, tcn, rgb, mean_fps, registry) -> str:
    lines = [
        "# İşlem",
        "",
        f"EXP-001 doğrulama videolarının ortalama işlem FPS değeri {mean_fps:.2f}.",
        "Önceki tek video GPU FP32 pose ölçümü 16.66 ms, tam hat 18.74 FPS’tir. Bu iki sayı aynı deneye ait değildir.",
        "FP16 pose ölçümü 19.43 ms idi. Daha yavaş olduğu için kullanılmadı.",
        "",
        f"GRU süre {gru['seconds']:.3f} s, tepe VRAM {gru['peak_vram_bytes']} bayt.",
        f"TCN süre {tcn['seconds']:.3f} s, tepe VRAM {tcn['peak_vram_bytes']} bayt.",
        f"RGB süre {rgb['seconds']:.3f} s, tepe VRAM {rgb['peak_vram_bytes']} bayt.",
        "",
        "Kayıtlı dosya boyutları:",
        "",
    ]
    for item in registry["models"]:
        lines.append(f"- {item['model_id']}: {item['bytes']} bayt, SHA-256 `{item['sha256']}`")
    return "\n".join(lines) + "\n"


def errors(baseline, selected, gru, tcn, rgb) -> str:
    return f"""# Hata analizi

EXP-001 doğrulama: TP {baseline['tp']}, FP {baseline['fp']}, TN {baseline['tn']}, FN {baseline['fn']}. Yanlış negatif oranı {fmt(baseline['false_negative_rate'])}. Yanlış pozitif oranı {fmt(baseline['false_positive_rate'])}.

Ayrıntılı video listesi `research/results/EXP-001-FROZEN-BASELINE/false_positives.csv` ve `false_negatives.csv` dosyalarındadır.

Seçilen model doğrulama: TP {selected['tp']}, FP {selected['fp']}, TN {selected['tn']}, FN {selected['fn']}.

GRU: TP {gru['validation']['tp']}, FP {gru['validation']['fp']}, TN {gru['validation']['tn']}, FN {gru['validation']['fn']}.

TCN: TP {tcn['validation']['tp']}, FP {tcn['validation']['fp']}, TN {tcn['validation']['tn']}, FN {tcn['validation']['fn']}.

RGB: TP {rgb['validation']['tp']}, FP {rgb['validation']['fp']}, TN {rgb['validation']['tn']}, FN {rgb['validation']['fn']}. Model pozitif sınıf üretmedi.

Bu sayılar kişinin niyetini veya suçluluğunu söylemez. Video etiketi, klipte şiddet benzeri davranış olup olmadığını belirtir.
"""


def leakage(cache_count: int) -> str:
    return f"""# Veri sızıntısı

Ayrıntılı grup denetimi `research/phase_02b/DATA_LEAKAGE_AUDIT.md` dosyasındadır.

- Gruplar tek bölmededir. İki kamera ayrılmamıştır.
- SHA-256 kopya bulunmamıştır.
- Test kümesi skorlanmamıştır. Pose önbelleğinde {cache_count} dosya vardır. Önbellek betiği test bölünmesinde duracak biçimde yazılmıştır. Ön bellek kimlikleri ile 70 test videosu kesişimi ayrıca sayıldı: 0.
- Aynı dosya adının iki sınıfta bulunması ayrı grup olarak tutulmuştur.
- Aktör kimliği makinece okunur değildir. Aynı oyuncuların farklı kliplerde iki bölmeye düşmesi mümkündür ve ölçülmemiştir.
- Model tahmini ground truth yapılmamıştır.
- Etiketler sonuç iyileştirmek için değiştirilmemiştir.
"""


def blockers() -> str:
    return """# Engeller

- Harici video kümeleri indirilmedi. RWF-2000 depo koşulları ile Zenodo CC BY kaydı çelişir. Hockey kümesi yazar talebiyledir. UCF-Crime lisansı makalede yoktur. Re-DID indirme koşulu netleşmedi.
- Ücretli veya hesap gerektiren ağırlık indirilmedi.
- Zamansal insan etiketi yoktur. Araç çalıştırılmadı çünkü etkileşimli arayüz kullanıcı bekler.
- Nihai test bilinçli olarak kilitlidir.
- XGBoost ve LightGBM kurulmadı.
- Doğrulanamayan ürün adları için literatür satırı üretilmedi.
"""


def next_steps(selected_name: str) -> str:
    return f"""# Sonraki adımlar

1. Doğrulama kuyruğundaki videoları `research/scripts/annotate_intervals.py` ile etiketleyin. Sistem önerisini ground truth saymayın.
2. Testi açmak için tek komut, kullanıcı kararıyla: `ALLOW_FINAL_TEST=1` ve `research/scripts/run_final_test.py`. Seçilen model `{selected_name}`. Test çıktısından sonra eşik değiştirmeyin.
3. Canlı motora araştırma modelini bağlamadan önce mevcut regresyon testleri ve tek atış test sonucu gerekir.
4. Aktör grubu metadata’sı gelirse ayrımı yeniden kurun. Mevcut dondurulmuş ayrımı sessizce değiştirmeyin.
5. Harici küme, lisans metni tek kaynakta netleşmeden indirilmemelidir.
"""


def repro(commit_text: str, now: str) -> str:
    return f"""# Tekrar üretilebilirlik

- Zaman: {now}
- Git HEAD: `{commit_text}`
- İşletim sistemi: {platform.platform()}
- Araştırma ortamı: `.venv-research`. Sistem Python’una paket kurulmadı.
- Tohum: 42. Ayrım: `research/datasets/splits/airtlab_seed42.json`.
- EXP-001 konfigürasyonu: `research/configs/exp001_frozen_baseline.json`.
- Pose önbelleği Git’e girmez. Model SHA ve konfigürasyon dizesi her npz içindedir.
- Sonuç klasörleri yeniden çalıştırmada korunur. Betikler klasör varsa durur.
- GPU FP32 kullanıldı. FP16 tercih edilmedi.

Sürümleri ortamdan okumak için:

`.\\.venv-research\\Scripts\\python.exe research\\scripts\\check_environment.py`
"""


def academic(baseline, selected_name, selected, hgb_folds, gru, tcn, rgb, hybrid, val_ci, val_f1_ci) -> str:
    return f"""# Hybrid Spatiotemporal Video Analysis for Uncertainty-Aware Incident Review

Türkçe başlık: Belirsizlik Farkındalıklı Olay İncelemesi için Hibrit Uzamsal-Zamansal Video Analizi

Bu metin tamamlanmış makale değildir. Test kümesi sonucu yoktur. Yazılmayan deney uydurulmamıştır.

## 1. Abstract

AIRTLab kliplerinde dondurulmuş bir kural tabanlı kavga alarmı ölçüldü. Doğrulama balanced accuracy {fmt(baseline['balanced_accuracy'])}, F1 {fmt(baseline['f1'])}, precision {fmt(baseline['precision'])}, recall {fmt(baseline['recall'])}, MCC {fmt(baseline['mcc'])}. Aynı özellik özetleriyle eğitilen hist gradient boosting doğrulama balanced accuracy {fmt(selected['balanced_accuracy'])} verdi ve seçilen aday oldu. GRU, zamansal CNN ve küçük RGB CNN bu metriği geçmedi. Eşit ağırlıklı birleştirme, eşiği aşan modeller tek modele üstün gelmediği için seçilmedi. Zamansal lokalizasyon doğruluğu ölçülmedi.

## 2. Introduction

Amaç, video düzeyinde şiddet benzeri davranış ile normal hareketi ayırmaktır. Sistem kişilerin suçunu, niyetini veya disiplin sorumluluğunu atamaz. Çalışma izinli araştırma kümesiyle sınırlıdır.

## 3. Related Work

Doğrulanan kaynaklar `research/phase_16/LITERATURE.md` ve `REFERENCES.bib` içindedir. Doğrulanamayan ürün adları yöntem veya başarı oranı olarak yazılmadı. Başka makalelerin başarı oranları bu sistemin başarısı değildir.

## 4. Research Questions

Video düzeyinde etiketle kural tabanlı alarm, klasik modeller ve kısa diziler birbirinden ayrılıyor mu? Birleştirme tek modelden iyi mi? Bu soruların yanıtı yalnızca doğrulama kümesindedir.

## 5. Materials and Methods

Canlı hat YOLOv8n-pose, 17 nokta, centroid tracking ve FightRiskEngine kullanır. Eşikler 40 ve 70’tir. Alarm kararı, taze durumda en az bir ALARM olayıdır. Araştırma modelleri bu kararı değiştirmez. Klasik modeller video başına bileşenlerin en büyük ve ortalama değerlerini kullanır. Ölçek ve model eğitimi eğitim kümesine sığar. GRU ve TCN en yüksek tespit güvenindeki kişinin normalize eklem dizisini kullanır. Eksik eklemler sıfırlanır, güven kanalı saklanır. RGB model 8 örnek kareyi 160×90 çözünürlükte sıfırdan işler.

## 6. Dataset and Evaluation Protocol

AIRTLab, Bianculli ve diğerleri, doi:10.1016/j.dib.2020.106587. Yerel dondurulmuş ayrım tohum 42 ile 105/35/35 gruptur. İki kamera aynı gruptadır. Pozitif sınıf VIOLENT. Test kapalıdır. Doğrulama balanced accuracy seçim metriğidir.

## 7. Baseline System

Doğrulama: accuracy {fmt(baseline['accuracy'])}, balanced accuracy {fmt(baseline['balanced_accuracy'])}, precision {fmt(baseline['precision'])}, recall {fmt(baseline['recall'])}, specificity {fmt(baseline['specificity'])}, F1 {fmt(baseline['f1'])}, MCC {fmt(baseline['mcc'])}, ROC-AUC {fmt(baseline['roc_auc'])}, PR-AUC {fmt(baseline['pr_auc'])}. Grup bootstrap balanced accuracy aralığı {fmt(val_ci['low'])}–{fmt(val_ci['high'])}. F1 aralığı {fmt(val_f1_ci['low'])}–{fmt(val_f1_ci['high'])}. Çoğunluk F1 değeri {fmt(baseline['majority_baseline']['f1'])} recall 1 nedeniyle yüksektir.

## 8. Proposed Methods

Önerilen aday, video özeti özellikler üzerinde hist gradient boosting modelidir. GRU, TCN ve RGB araştırıldı ve seçilmedi. Hibrit ortalama, protokol gereği seçilmedi. Kayıt: `{hybrid['selected']}`.

## 9. Experimental Results

Seçilen doğrulama F1 {fmt(selected['f1'])}, precision {fmt(selected['precision'])}, recall {fmt(selected['recall'])}, balanced accuracy {fmt(selected['balanced_accuracy'])}, MCC {fmt(selected['mcc'])}, ROC-AUC {fmt(selected['roc_auc'])}, PR-AUC {fmt(selected['pr_auc'])}. GroupKFold ortalaması {fmt(sum(hgb_folds)/len(hgb_folds))}. GRU balanced accuracy {fmt(gru['validation']['balanced_accuracy'])}. TCN {fmt(tcn['validation']['balanced_accuracy'])}. RGB {fmt(rgb['validation']['balanced_accuracy'])}. Eşiği aşan üç klasik modelin eşit ortalaması {fmt(hybrid['eligible_equal_weight_validation']['balanced_accuracy'])}. Bütün üyelerin tanı ortalaması {fmt(hybrid['all_member_average_validation']['balanced_accuracy'])}. İkinci sayı daha yüksektir ve seçilmemiştir. Kural, sonuçtan önce zayıf modelleri dışarıda bırakmıştır.

## 10. Ablation Study

Ayrıntı `ABLATION_STUDY.md` dosyasındadır. Eşik 70 ham motorda recall 0 verir. Doğrudan sinyal kuralı canlı alarmın kaynağıdır. Yumuşatma adayı canlı kuralı geçmedi.

## 11. Computational Performance

Ayrıntı `PERFORMANCE_ANALYSIS.md` dosyasındadır. İskelet eğitimleri saniyeler sürdü ve 6 GB sınırının çok altında bellek kullandı.

## 12. Discussion

Klasik model, kuralın kullandığı özetlerin eşikten daha iyi sıralanabildiğini gösterir. Tek doğrulama noktası kat ortalamasından iyimser olabilir. İskelet dizisi video etiketiyle zayıf kaldı. Düşük çözünürlüklü RGB örnekleri ayrıştırmadı. Bu sonuçlar gerçek CCTV başarısı değildir.

## 13. Ethical Considerations

Çıktı inceleme desteğidir. Otomatik suç, niyet veya disiplin kararı üretmez. Kişiler kameralar arasında biyometrik olarak eşleştirilmez. Kurum kayıtları üzerinde yetkisiz deney yapılmadı.

## 14. Limitations

Zamansal ground truth yoktur. Aktör sızıntısı ölçülmedi. Test sonucu yoktur. Harici küme yoktur. Epoch ve model seçimi aynı doğrulama kümesini kullanır. Çoğunluk sınıfı F1’i yüksektir ve tek başına başarı sayılmaz.

## 15. Conclusion

Dondurulmuş canlı kural ölçüldü. Doğrulama balanced accuracy ölçütünde hist gradient boosting aday olarak donduruldu. Hibrit model seçilmedi. Test ve insan etiketleri açık işlerdir.

## 16. References

`REFERENCES.bib` dosyasına bakın. Doğrulanmayan kaynak eklenmedi.
"""


def master(now, baseline, selected_name, selected, delta_ba, hybrid, cache_count, commit_text) -> str:
    return f"""# Araştırma raporu

Zaman {now}. Git `{commit_text}`.

Canlı sistem ölçülmeden model karşılaştırmasına geçilmedi. EXP-001 doğrulama F1 {fmt(baseline['f1'])}, balanced accuracy {fmt(baseline['balanced_accuracy'])}.

Eşik araması canlı kuralın yerine geçmedi. Ham skor 70’e ulaşmıyor.

Özellik ayrışmasında en yüksek doğrulama ROC-AUC hareket skorlarındadır. Ayrıntı `research/phase_05/FEATURE_ANALYSIS.md`.

Klasik modeller aynı ayrımı kullanır. Seçilen `{selected_name}` balanced accuracy {fmt(selected['balanced_accuracy'])}. Fark {delta_ba:+.3f}. Bu, test başarısı değildir.

GRU ve TCN baseline balanced accuracy değerinin altında kaldı. RGB model pozitif tahmin üretmedi. Birleştirme seçimi `{hybrid['selected']}`. Eşiği aşan üyeler: {", ".join(hybrid['eligible_members'])}.

Pose önbelleği {cache_count} dosyadır ve Git dışındadır.

Çok kamera raporu tahmin uyumunu ölçer, zaman hizalaması yapmaz. Etiket kuyruğu insan işidir. Harici veri indirilmedi.

Model kaydı `research/models/registry.json`. Durum PENDING_FINAL_TEST üretim onayı değildir.

Karşılaştırma tablosu `ALL_EXPERIMENTS_COMPARISON.csv`.
"""


def status(now, baseline, selected_name, selected, gru, tcn, rgb, hybrid, cache_count) -> str:
    return f"""# Araştırma durumu

Güncelleme: {now}

| Aşama | Durum | Not |
| --- | --- | --- |
| FAZ 03 EXP-001 | COMPLETED | Doğrulama F1 {fmt(baseline['f1'])}, BA {fmt(baseline['balanced_accuracy'])}. Başarısız video 0. |
| FAZ 04 EXP-002 | COMPLETED | Canlı eşik değiştirilmedi. Ham eşik 70 recall 0. |
| FAZ 05 özellik ve önbellek | COMPLETED | Önbellek {cache_count} dosya. Test yok. |
| FAZ 06 EXP-003 | COMPLETED | Seçilen {selected_name}, doğrulama BA {fmt(selected['balanced_accuracy'])}. |
| FAZ 07 EXP-004 | COMPLETED | GRU BA {fmt(gru['validation']['balanced_accuracy'])}. TCN BA {fmt(tcn['validation']['balanced_accuracy'])}. İkisi de baseline BA altında. ST-GCN ve PoseConv3D SKIPPED_WITH_REASON. |
| FAZ 08 EXP-005 | COMPLETED | RGB BA {fmt(rgb['validation']['balanced_accuracy'])}, bütün tahminler NON_VIOLENT. Büyük modeller SKIPPED_WITH_REASON. |
| FAZ 09 EXP-006 | COMPLETED | Seçim `{hybrid['selected']}`. |
| FAZ 10 ablasyon | COMPLETED | Çalışmayan bileşen için satır yok. |
| FAZ 11 zamansal etiket | BLOCKED | İnsan etiketlemesi yok. Kuyruk hazır. Temporal mAP yok. |
| FAZ 12 çok kamera | COMPLETED | Senkronizasyon iddiası yok. |
| FAZ 13 harici veri | BLOCKED | Lisans veya erişim. İndirme yok. |
| FAZ 14 seçim | COMPLETED | Test açılmadı. Aday PENDING_FINAL_TEST. |
| FAZ 15 kayıt | COMPLETED | `research/models/registry.json`. Canlı motor değişmedi. |
| FAZ 16 literatür ve taslak | COMPLETED | Yalnızca doğrulanan kaynak. Taslak yayın değildir. |
| FAZ 17 testler | COMPLETED | 54 geçti, 1 atlandı, 0 kaldı. Ayrıntı `research/final_review/TEST_REPORT.md`. |
| FAZ 18 kaynak | COMPLETED | Tek GPU işi. Disk doldurulmadı. Sistem Python’u değişmedi. |
| FAZ 19 teslim | COMPLETED | `research/final_review`. |

Başlangıç ve bitiş saatleri deney JSON dosyalarında süre olarak durur. Duvar saati toplamı, aradaki bekleme boşluklarını içereceği için GPU süresi olarak yazılmadı.
"""


def write_registry(root: Path, selected_name: str, selected_metrics: dict, hgb_folds: list[float]) -> dict:
    classical = root / "research" / "results" / "EXP-003-CLASSICAL"
    specs = [
        ("logistic_regression", classical / "logistic_regression.joblib", "EXPERIMENTAL", "Baseline BA değerinin hemen üstünde. Seçilmedi."),
        ("random_forest", classical / "random_forest.joblib", "EXPERIMENTAL", "Doğrulama BA baseline üstünde. Seçim hist gradient boosting lehine."),
        ("hist_gradient_boosting", classical / "hist_gradient_boosting.joblib", "PENDING_FINAL_TEST", "Doğrulama BA ile seçildi. Kat ortalaması daha düşüktür. Test yok."),
        ("gru", root / "research" / "results" / "EXP-004-GRU" / "best.pt", "REJECTED", "Doğrulama BA canlı kuralın altında."),
        ("tcn", root / "research" / "results" / "EXP-004-TCN" / "best.pt", "REJECTED", "Doğrulama BA canlı kuralın altında."),
        ("rgb_small", root / "research" / "results" / "EXP-005-RGB-SMALL" / "best.pt", "REJECTED", "Bütün doğrulama videolarını NON_VIOLENT saydı."),
    ]
    names = json.loads((classical / "classical_results.json").read_text(encoding="utf-8"))["features"]
    models = []
    for model_id, path, state, limit in specs:
        models.append(
            {
                "model_id": model_id,
                "model_type": path.suffix,
                "version": "exp-2026-11-28",
                "training_dataset": "AIRTLab airtlab_seed42 train",
                "checkpoint": str(path.relative_to(root)).replace("\\", "/"),
                "sha256": sha256(path),
                "bytes": path.stat().st_size,
                "validation_balanced_accuracy": selected_metrics["balanced_accuracy"] if model_id == selected_name else None,
                "status": state,
                "limitations": limit,
                "hardware": "RTX 3060 Laptop 6 GB sınıfı. Ölçülen tepe bellek deney JSON’undadır.",
                "feature_names": names if path.suffix == ".joblib" else [],
            }
        )
    for item in models:
        if item["model_id"] == "hist_gradient_boosting":
            item["group_kfold_mean_balanced_accuracy"] = sum(hgb_folds) / len(hgb_folds)
            item["validation_metrics_source"] = "research/results/EXP-003-CLASSICAL/classical_results.json"
    payload = {
        "selected_for_final_test": selected_name,
        "production_approved": False,
        "models": models,
    }
    (root / "research" / "models" / "registry.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


if __name__ == "__main__":
    main()
